"""Add the first-release problem and judging model fields.

Revision ID: 9b7e2b4c1a61
Revises: 401c14f5d0af
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "9b7e2b4c1a61"
down_revision: Union[str, Sequence[str], None] = "401c14f5d0af"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


problem_status = postgresql.ENUM("DRAFT", "PUBLISHED", "ARCHIVED", name="ProblemStatus")
submission_status = postgresql.ENUM(
    "PENDING", "QUEUED", "RUNNING", "COMPLETED", "FAILED", name="SubmissionStatus"
)
submission_verdict = postgresql.ENUM(
    "ACCEPTED",
    "WRONG_ANSWER",
    "TIME_LIMIT_EXCEEDED",
    "MEMORY_LIMIT_EXCEEDED",
    "RUNTIME_ERROR",
    "COMPILATION_ERROR",
    "INTERNAL_ERROR",
    name="SubmissionVerdict",
)


def upgrade() -> None:
    bind = op.get_bind()
    problem_status.create(bind, checkfirst=True)

    # Split the legacy enum, which mixed processing states and verdicts, into
    # the requested processing status and final verdict fields.
    op.execute("ALTER TYPE \"SubmissionStatus\" RENAME TO \"LegacySubmissionStatus\"")
    submission_status.create(bind, checkfirst=True)
    submission_verdict.create(bind, checkfirst=True)

    op.add_column("problems", sa.Column("time_limit_ms", sa.Integer(), nullable=True))
    op.add_column("problems", sa.Column("memory_limit_mb", sa.Integer(), nullable=True))
    op.add_column(
        "problems",
        sa.Column("status", problem_status, nullable=False, server_default="DRAFT"),
    )
    op.add_column("problems", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        "UPDATE problems SET time_limit_ms = time_limit, memory_limit_mb = memory_limit, "
        "difficulty = COALESCE(difficulty, 'EASY'::\"Difficulty\"), updated_at = CURRENT_TIMESTAMP"
    )
    op.alter_column("problems", "time_limit_ms", nullable=False)
    op.alter_column("problems", "memory_limit_mb", nullable=False)
    op.alter_column("problems", "updated_at", nullable=False)
    op.alter_column("problems", "difficulty", nullable=False)
    for column in ("sampleInput", "sampleOutput", "inputFormat", "outputFormat", "time_limit", "memory_limit"):
        op.alter_column("problems", column, nullable=True)
    # Existing constraints were free-form text; wrap them in a JSON array so
    # their contents survive the new JSON representation without parse errors.
    op.alter_column(
        "problems",
        "constraints",
        type_=postgresql.JSON(astext_type=sa.Text()),
        postgresql_using="json_build_array(constraints)",
    )
    op.alter_column(
        "problems", "created_at", type_=sa.DateTime(timezone=True),
        postgresql_using="created_at AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "users", "created_at", type_=sa.DateTime(timezone=True),
        postgresql_using="created_at AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "users", "tokenExpiry", type_=sa.DateTime(timezone=True),
        postgresql_using='"tokenExpiry" AT TIME ZONE \'UTC\'',
    )
    op.alter_column(
        "sessions", "expiresAt", type_=sa.DateTime(timezone=True),
        postgresql_using='"expiresAt" AT TIME ZONE \'UTC\'',
    )
    op.alter_column(
        "sessions", "createdAt", type_=sa.DateTime(timezone=True),
        postgresql_using='"createdAt" AT TIME ZONE \'UTC\'',
    )

    # Store language records for the initial supported set. Keep language_id
    # nullable during backfill so existing submissions can be assigned safely.
    op.create_table(
        "programming_languages",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("version", sa.String(length=50), nullable=False),
        sa.Column("file_extension", sa.String(length=20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", "version", name="uq_programming_languages_name_version"),
    )
    op.create_index("ix_programming_languages_name", "programming_languages", ["name"])
    op.execute(
        "INSERT INTO programming_languages (name, display_name, version, file_extension, is_active) VALUES "
        "('cpp', 'C++', '17', '.cpp', TRUE), ('python', 'Python', '3', '.py', TRUE), "
        "('java', 'Java', '17', '.java', TRUE)"
    )

    op.add_column("submissions", sa.Column("language_id", sa.Integer(), nullable=True))
    op.add_column("submissions", sa.Column("source_code", sa.Text(), nullable=True))
    op.add_column("submissions", sa.Column("verdict", submission_verdict, nullable=True))
    op.add_column("submissions", sa.Column("execution_time_ms", sa.Integer(), nullable=True))
    op.add_column("submissions", sa.Column("memory_used_kb", sa.Integer(), nullable=True))
    op.add_column("submissions", sa.Column("passed_test_cases", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("submissions", sa.Column("total_test_cases", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("submissions", sa.Column("judged_at", sa.DateTime(timezone=True), nullable=True))
    op.alter_column("submissions", "code", nullable=True)
    op.execute(
        "UPDATE submissions SET source_code = code, execution_time_ms = execution_time, "
        "memory_used_kb = memory_used, language_id = CASE "
        "WHEN lower(COALESCE(language, '')) LIKE '%python%' OR lower(COALESCE(language, '')) LIKE '%py%' "
        "THEN (SELECT id FROM programming_languages WHERE name = 'python') "
        "WHEN lower(COALESCE(language, '')) LIKE '%java%' "
        "THEN (SELECT id FROM programming_languages WHERE name = 'java') "
        "ELSE (SELECT id FROM programming_languages WHERE name = 'cpp') END"
    )
    op.alter_column("submissions", "language_id", nullable=False)
    op.alter_column("submissions", "source_code", nullable=False)
    op.alter_column("submissions", "created_at", type_=sa.DateTime(timezone=True),
                    postgresql_using="created_at AT TIME ZONE 'UTC'")
    # Capture the old verdict-like status values before replacing the enum.
    op.execute(
        "UPDATE submissions SET verdict = CASE status::text "
        "WHEN 'ACCEPTED' THEN 'ACCEPTED'::\"SubmissionVerdict\" "
        "WHEN 'WRONG_ANSWER' THEN 'WRONG_ANSWER'::\"SubmissionVerdict\" "
        "WHEN 'TIME_LIMIT_EXCEEDED' THEN 'TIME_LIMIT_EXCEEDED'::\"SubmissionVerdict\" "
        "WHEN 'MEMORY_LIMIT_EXCEEDED' THEN 'MEMORY_LIMIT_EXCEEDED'::\"SubmissionVerdict\" "
        "WHEN 'RUNTIME_ERROR' THEN 'RUNTIME_ERROR'::\"SubmissionVerdict\" "
        "WHEN 'COMPILATION_ERROR' THEN 'COMPILATION_ERROR'::\"SubmissionVerdict\" "
        "ELSE NULL END"
    )
    op.alter_column(
        "submissions", "status", type_=submission_status,
        postgresql_using=(
            "CASE WHEN status::text = 'PENDING' THEN 'PENDING' "
            "WHEN status::text = 'RUNNING' THEN 'RUNNING' ELSE 'COMPLETED' END::\"SubmissionStatus\""
        ),
    )
    op.create_foreign_key(
        "fk_submissions_language_id_programming_languages", "submissions", "programming_languages",
        ["language_id"], ["id"], ondelete="RESTRICT",
    )
    op.create_index("ix_submissions_user_created_at", "submissions", ["user_id", "created_at"])
    op.create_index("ix_submissions_problem_created_at", "submissions", ["problem_id", "created_at"])
    op.create_index("ix_submissions_status", "submissions", ["status"])

    # Convert the path-backed legacy test-case table into the database-backed
    # table. Original paths remain available in nullable compatibility columns.
    op.rename_table("testcases", "test_cases")
    op.alter_column("test_cases", "input_path", nullable=True)
    op.alter_column("test_cases", "output_path", nullable=True)
    op.alter_column("test_cases", "is_hidden", nullable=True)
    op.add_column("test_cases", sa.Column("input_data", sa.Text(), nullable=True))
    op.add_column("test_cases", sa.Column("expected_output", sa.Text(), nullable=True))
    op.add_column("test_cases", sa.Column("is_sample", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("test_cases", sa.Column("sequence_number", sa.Integer(), nullable=True))
    op.add_column("test_cases", sa.Column("created_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        "WITH numbered AS (SELECT id, row_number() OVER (PARTITION BY problem_id ORDER BY id) AS seq "
        "FROM test_cases) UPDATE test_cases SET sequence_number = numbered.seq, "
        "input_data = '', expected_output = '', created_at = CURRENT_TIMESTAMP "
        "FROM numbered WHERE test_cases.id = numbered.id"
    )
    op.alter_column("test_cases", "input_data", nullable=False)
    op.alter_column("test_cases", "expected_output", nullable=False)
    op.alter_column("test_cases", "sequence_number", nullable=False)
    op.alter_column("test_cases", "created_at", nullable=False)
    op.create_index("ix_test_cases_problem_id", "test_cases", ["problem_id"])
    op.create_unique_constraint("uq_test_cases_problem_sequence", "test_cases", ["problem_id", "sequence_number"])

    # Reuse the existing per-submission result table and preserve its rows.
    op.drop_index("ix_submission_results_submission_id", table_name="submission_results")
    op.drop_index("ix_submission_results_testcase_id", table_name="submission_results")
    op.rename_table("submission_results", "submission_test_results")
    op.alter_column("submission_test_results", "testcase_id", new_column_name="test_case_id")
    op.alter_column("submission_test_results", "execution_time", new_column_name="execution_time_ms")
    op.alter_column(
        "submission_test_results", "status", type_=sa.String(length=30),
        postgresql_using="status::text",
    )
    op.add_column("submission_test_results", sa.Column("memory_used_kb", sa.Integer(), nullable=True))
    op.create_index("ix_submission_test_results_submission_id", "submission_test_results", ["submission_id"])
    op.create_index("ix_submission_test_results_test_case_id", "submission_test_results", ["test_case_id"])


def downgrade() -> None:
    # Downgrade removes the new foundation and restores the legacy status type.
    op.drop_index("ix_submission_test_results_test_case_id", table_name="submission_test_results")
    op.drop_index("ix_submission_test_results_submission_id", table_name="submission_test_results")
    op.drop_column("submission_test_results", "memory_used_kb")
    op.alter_column(
        "submission_test_results", "status",
        type_=postgresql.ENUM(
            "PENDING", "RUNNING", "ACCEPTED", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED",
            "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", name="LegacySubmissionStatus",
        ),
        postgresql_using="status::\"LegacySubmissionStatus\"",
    )
    op.alter_column("submission_test_results", "execution_time_ms", new_column_name="execution_time")
    op.alter_column("submission_test_results", "test_case_id", new_column_name="testcase_id")
    op.rename_table("submission_test_results", "submission_results")
    op.create_index("ix_submission_results_submission_id", "submission_results", ["submission_id"])
    op.create_index("ix_submission_results_testcase_id", "submission_results", ["testcase_id"])
    op.drop_constraint("uq_test_cases_problem_sequence", "test_cases", type_="unique")
    op.drop_index("ix_test_cases_problem_id", table_name="test_cases")
    op.drop_column("test_cases", "created_at")
    op.drop_column("test_cases", "sequence_number")
    op.drop_column("test_cases", "is_sample")
    op.drop_column("test_cases", "expected_output")
    op.drop_column("test_cases", "input_data")
    op.rename_table("test_cases", "testcases")
    op.drop_index("ix_submissions_status", table_name="submissions")
    op.drop_index("ix_submissions_problem_created_at", table_name="submissions")
    op.drop_index("ix_submissions_user_created_at", table_name="submissions")
    op.drop_constraint("fk_submissions_language_id_programming_languages", "submissions", type_="foreignkey")
    op.alter_column(
        "submissions", "status", type_=postgresql.ENUM(
            "PENDING", "RUNNING", "ACCEPTED", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED",
            "MEMORY_LIMIT_EXCEEDED", "RUNTIME_ERROR", "COMPILATION_ERROR", name="LegacySubmissionStatus",
        ), postgresql_using=(
            "CASE WHEN verdict IS NOT NULL THEN verdict::text "
            "WHEN status::text IN ('PENDING', 'RUNNING') THEN status::text "
            "ELSE 'PENDING' END::\"LegacySubmissionStatus\""
        ),
    )
    for column in ("judged_at", "total_test_cases", "passed_test_cases", "memory_used_kb", "execution_time_ms", "verdict", "source_code", "language_id"):
        op.drop_column("submissions", column)
    op.drop_index("ix_programming_languages_name", table_name="programming_languages")
    op.drop_table("programming_languages")
    for column in ("updated_at", "status", "memory_limit_mb", "time_limit_ms"):
        op.drop_column("problems", column)
    op.execute("ALTER TYPE \"LegacySubmissionStatus\" RENAME TO \"SubmissionStatus\"")
    op.alter_column("users", "created_at", type_=sa.DateTime(timezone=False),
                    postgresql_using="created_at AT TIME ZONE 'UTC'")
    op.alter_column("users", "tokenExpiry", type_=sa.DateTime(timezone=False),
                    postgresql_using='"tokenExpiry" AT TIME ZONE \'UTC\'')
    op.alter_column("sessions", "expiresAt", type_=sa.DateTime(timezone=False),
                    postgresql_using='"expiresAt" AT TIME ZONE \'UTC\'')
    op.alter_column("sessions", "createdAt", type_=sa.DateTime(timezone=False),
                    postgresql_using='"createdAt" AT TIME ZONE \'UTC\'')
    submission_verdict.drop(op.get_bind(), checkfirst=True)
    problem_status.drop(op.get_bind(), checkfirst=True)
