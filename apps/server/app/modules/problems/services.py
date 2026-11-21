import re
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.models import Difficulty, Problem, TestCase
from app.shared.errors.api_error import ApiError
from app.shared.errors.error_codes import ErrorCodes


def generate_slug(title: str) -> str:
    slug = title.lower().strip()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"\s+", "-", slug)
    return re.sub(r"-+", "-", slug)


def _serialize_problem(db: DbSession, problem: Problem) -> dict[str, Any]:
    # Select only public sample fields. Hidden rows and their data are never
    # loaded by this public API path.
    examples = [
        {"input": input_data, "output": expected_output}
        for input_data, expected_output in db.execute(
            select(TestCase.input_data, TestCase.expected_output)
            .where(TestCase.problem_id == problem.id, TestCase.is_sample.is_(True))
            .order_by(TestCase.sequence_number)
        )
    ]
    return {
        "id": problem.id,
        "title": problem.title,
        "slug": problem.slug,
        "description": problem.description,
        "sampleInput": examples[0]["input"] if examples else problem.sampleInput,
        "sampleOutput": examples[0]["output"] if examples else problem.sampleOutput,
        "examples": examples,
        "inputFormat": problem.inputFormat,
        "outputFormat": problem.outputFormat,
        "constraints": problem.constraints,
        "difficulty": problem.difficulty,
        "timeLimit": problem.time_limit_ms,
        "memoryLimit": problem.memory_limit_mb,
        "createdAt": problem.created_at.isoformat() if isinstance(problem.created_at, datetime) else problem.created_at,
    }


def check_title_unique(db: DbSession, title: str, exclude_id: int | None = None) -> str:
    slug = generate_slug(title)
    existing = db.scalar(select(Problem).where(Problem.slug == slug))

    if existing and existing.id != exclude_id:
        raise ApiError(
            409,
            ErrorCodes.CONFLICT,
            "Problem with this title already exists",
        )

    return slug


def get_problem(db: DbSession, slug: str) -> dict[str, Any]:
    problem = db.scalar(select(Problem).where(Problem.slug == slug))
    if not problem:
        raise ApiError(
            404,
            ErrorCodes.INVALID_INPUT,
            "Problem not found",
        )

    return _serialize_problem(db, problem)


def create_problem(db: DbSession, problem: dict[str, Any]) -> dict[str, Any]:
    slug = check_title_unique(db, problem["title"])

    new_problem = Problem(
        slug=slug,
        title=problem["title"],
        description=problem["description"],
        difficulty=problem.get("difficulty") or Difficulty.EASY,
        time_limit_ms=problem["timeLimit"],
        memory_limit_mb=problem["memoryLimit"],
        constraints=problem["constraints"] if isinstance(problem["constraints"], list) else [problem["constraints"]],
        timeLimit=problem["timeLimit"],
        memoryLimit=problem["memoryLimit"],
        sampleInput=problem["sampleInput"],
        sampleOutput=problem["sampleOutput"],
        inputFormat=problem["inputFormat"],
        outputFormat=problem["outputFormat"],
    )

    db.add(new_problem)
    db.commit()
    db.refresh(new_problem)

    return _serialize_problem(db, new_problem)


def update_problem(db: DbSession, problem: dict[str, Any]) -> dict[str, Any]:
    slug = generate_slug(problem["title"])
    current_problem = db.scalar(select(Problem).where(Problem.slug == slug))

    if not current_problem:
        raise ApiError(
            401,
            ErrorCodes.INVALID_INPUT,
            "Problem with this title does not exist",
        )

    update_fields = [
        "description",
        "difficulty",
        "time_limit_ms",
        "memory_limit_mb",
        "sampleInput",
        "sampleOutput",
        "inputFormat",
        "outputFormat",
        "constraints",
    ]

    for field in update_fields:
        value = problem.get(field)
        if value is not None:
            if field == "difficulty" and not value:
                continue
            if field == "constraints" and not isinstance(value, list):
                value = [value]
            setattr(current_problem, field, value)

    # Keep the established API's camel-case values in sync with the new fields.
    if problem.get("timeLimit") is not None:
        current_problem.time_limit_ms = problem["timeLimit"]
        current_problem.timeLimit = problem["timeLimit"]
    if problem.get("memoryLimit") is not None:
        current_problem.memory_limit_mb = problem["memoryLimit"]
        current_problem.memoryLimit = problem["memoryLimit"]

    db.commit()
    db.refresh(current_problem)

    return _serialize_problem(db, current_problem)
