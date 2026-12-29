from typing import Any

from fastapi import APIRouter, Body, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.config.database import get_db
from app.models import Problem
from app.modules.problems.services import create_problem as create_problem_service
from app.modules.problems.services import get_problem as get_problem_service
from app.modules.problems.services import serialize_problem as serialize_problem_service
from app.modules.problems.services import update_problem as update_problem_service
from app.shared.utils.auth import verify_access_token

router = APIRouter(dependencies=[Depends(verify_access_token)])


@router.get("")
def list_problems(
    db: DbSession = Depends(get_db),
) -> list[dict[str, Any]]:
    problems = db.scalars(select(Problem).order_by(Problem.created_at.desc())).all()
    return [serialize_problem_service(db, problem) for problem in problems]


@router.get("/{slug}")
def get_problem(
    slug: str,
    db: DbSession = Depends(get_db),
) -> dict[str, Any]:
    return get_problem_service(db, slug)


@router.post("/create_problem", status_code=201)
def create_problem(
    body: dict[str, Any] = Body(default_factory=dict),
    db: DbSession = Depends(get_db),
) -> dict[str, Any]:
    return create_problem_service(db, body["problem"])


@router.post("/update_problem", status_code=201)
def update_problem(
    body: dict[str, Any] = Body(default_factory=dict),
    db: DbSession = Depends(get_db),
) -> dict[str, Any]:
    return update_problem_service(db, body["problem"])
