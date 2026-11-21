from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SqlEnum,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ENUM as PgEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship, synonym

from app.config.database import Base


class Difficulty(str, Enum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"


class ProblemStatus(str, Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class SubmissionStatus(str, Enum):
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class SubmissionVerdict(str, Enum):
    ACCEPTED = "ACCEPTED"
    WRONG_ANSWER = "WRONG_ANSWER"
    TIME_LIMIT_EXCEEDED = "TIME_LIMIT_EXCEEDED"
    MEMORY_LIMIT_EXCEEDED = "MEMORY_LIMIT_EXCEEDED"
    RUNTIME_ERROR = "RUNTIME_ERROR"
    COMPILATION_ERROR = "COMPILATION_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


# Keep the original PostgreSQL enum names where they already exist. The
# migration below replaces the legacy submission enum with the processing enum.
difficulty_enum = PgEnum(
    Difficulty, name="Difficulty", values_callable=lambda enum: [item.value for item in enum]
)
problem_status_enum = SqlEnum(
    ProblemStatus, name="ProblemStatus", values_callable=lambda enum: [item.value for item in enum]
)
submission_status_enum = SqlEnum(
    SubmissionStatus,
    name="SubmissionStatus",
    values_callable=lambda enum: [item.value for item in enum],
)
submission_verdict_enum = SqlEnum(
    SubmissionVerdict,
    name="SubmissionVerdict",
    values_callable=lambda enum: [item.value for item in enum],
)
role_enum = PgEnum("Admin", "User", "Setter", name="Role", create_type=False)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column("password_hash", String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Existing account verification/auth fields remain while current API code uses them.
    role: Mapped[str] = mapped_column(role_enum, default="User", nullable=False)
    isVerified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verificationToken: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tokenExpiry: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    passwordHash = synonym("password_hash")
    createdAt = synonym("created_at")

    sessions: Mapped[list["Session"]] = relationship(back_populates="user")
    submissions: Mapped[list["Submission"]] = relationship(back_populates="user")


class Session(Base):
    """Existing refresh-token session model used by the authentication API."""

    __tablename__ = "sessions"
    __table_args__ = (Index("ix_sessions_userId", "userId"), Index("ix_sessions_expiresAt", "expiresAt"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    userId: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    refreshHash: Mapped[str] = mapped_column(String(255))
    userAgent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ipAddress: Mapped[str | None] = mapped_column(String(45), nullable=True)
    expiresAt: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    createdAt: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    user: Mapped[User] = relationship(back_populates="sessions")


class Problem(Base):
    __tablename__ = "problems"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(300), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(difficulty_enum, nullable=False)
    constraints: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    time_limit_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    memory_limit_mb: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[ProblemStatus] = mapped_column(problem_status_enum, default=ProblemStatus.DRAFT, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    # Legacy API fields retained for compatibility with the existing problem routes.
    sampleInput: Mapped[str | None] = mapped_column(Text, nullable=True)
    sampleOutput: Mapped[str | None] = mapped_column(Text, nullable=True)
    inputFormat: Mapped[str | None] = mapped_column(Text, nullable=True)
    outputFormat: Mapped[str | None] = mapped_column(Text, nullable=True)
    timeLimit: Mapped[int | None] = mapped_column("time_limit", Integer, nullable=True)
    memoryLimit: Mapped[int | None] = mapped_column("memory_limit", Integer, nullable=True)
    createdAt = synonym("created_at")

    test_cases: Mapped[list["TestCase"]] = relationship(
        back_populates="problem", cascade="all, delete-orphan", order_by="TestCase.sequence_number"
    )
    submissions: Mapped[list["Submission"]] = relationship(back_populates="problem")


class ProgrammingLanguage(Base):
    __tablename__ = "programming_languages"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_programming_languages_name_version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    submissions: Mapped[list["Submission"]] = relationship(back_populates="language")


class TestCase(Base):
    __tablename__ = "test_cases"
    __table_args__ = (
        Index("ix_test_cases_problem_id", "problem_id"),
        UniqueConstraint("problem_id", "sequence_number", name="uq_test_cases_problem_sequence"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("problems.id", ondelete="CASCADE"), nullable=False)
    input_data: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Legacy columns retained after the old testcase table is renamed.
    inputPath: Mapped[str | None] = mapped_column("input_path", String, nullable=True)
    outputPath: Mapped[str | None] = mapped_column("output_path", String, nullable=True)
    isHidden: Mapped[bool | None] = mapped_column("is_hidden", Boolean, nullable=True)

    problem: Mapped[Problem] = relationship(back_populates="test_cases")
    submission_results: Mapped[list["SubmissionTestResult"]] = relationship(back_populates="test_case")


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        Index("ix_submissions_user_created_at", "user_id", "created_at"),
        Index("ix_submissions_problem_created_at", "problem_id", "created_at"),
        Index("ix_submissions_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    problem_id: Mapped[int] = mapped_column(ForeignKey("problems.id", ondelete="CASCADE"), nullable=False)
    language_id: Mapped[int] = mapped_column(ForeignKey("programming_languages.id", ondelete="RESTRICT"), nullable=False)
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[SubmissionStatus] = mapped_column(submission_status_enum, default=SubmissionStatus.PENDING, nullable=False)
    verdict: Mapped[SubmissionVerdict | None] = mapped_column(submission_verdict_enum, nullable=True)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    memory_used_kb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    passed_test_cases: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_test_cases: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    judged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Legacy columns retained for rows and callers created before this schema.
    legacy_language: Mapped[str | None] = mapped_column("language", String(20), nullable=True)
    code: Mapped[str | None] = mapped_column(Text, nullable=True)
    executionTime: Mapped[int | None] = mapped_column("execution_time", Integer, nullable=True)
    memoryUsed: Mapped[int | None] = mapped_column("memory_used", Integer, nullable=True)
    createdAt = synonym("created_at")

    user: Mapped[User] = relationship(back_populates="submissions")
    problem: Mapped[Problem] = relationship(back_populates="submissions")
    language: Mapped[ProgrammingLanguage] = relationship(back_populates="submissions", foreign_keys=[language_id])
    test_results: Mapped[list["SubmissionTestResult"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )


class SubmissionTestResult(Base):
    __tablename__ = "submission_test_results"
    __table_args__ = (
        Index("ix_submission_test_results_submission_id", "submission_id"),
        Index("ix_submission_test_results_test_case_id", "test_case_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False)
    test_case_id: Mapped[int] = mapped_column(ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    memory_used_kb: Mapped[int | None] = mapped_column(Integer, nullable=True)

    submission: Mapped[Submission] = relationship(back_populates="test_results")
    test_case: Mapped[TestCase] = relationship(back_populates="submission_results")
