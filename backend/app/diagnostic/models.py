from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Question(Base):
    __tablename__ = "diagnostic_questions"
    __table_args__ = (UniqueConstraint("version", "position"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    version: Mapped[int]
    track_id: Mapped[str] = mapped_column(ForeignKey("tracks.id"))
    position: Mapped[int]
    type: Mapped[str] = mapped_column(String(16))
    prompt: Mapped[str]
    options: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    answer_key: Mapped[str | dict | None] = mapped_column(JSONB(none_as_null=True))
    criteria: Mapped[list[str] | None] = mapped_column(JSONB(none_as_null=True))


class Diagnostic(Base):
    __tablename__ = "diagnostics"
    __table_args__ = (
        CheckConstraint(
            "status IN ('in_progress','skipped','checking','completed')",
            name="ck_diagnostic_status",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    version: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(16))
    current_question_id: Mapped[str | None] = mapped_column(ForeignKey("diagnostic_questions.id"))
    answers: Mapped[dict] = mapped_column(JSONB)
    scores: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    check_id: Mapped[UUID | None]
    check_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    check_unavailable: Mapped[bool] = mapped_column(default=False)
    saved_at_ms: Mapped[int | None] = mapped_column(BigInteger)

    def is_old_draft(self, saved_at_ms: int | None) -> bool:
        return (
            saved_at_ms is not None
            and self.saved_at_ms is not None
            and saved_at_ms <= self.saved_at_ms
        )

    def save_draft(self, answers: dict, current_question_id: str, saved_at_ms: int | None) -> None:
        self.answers = answers
        self.current_question_id = current_question_id
        self.status = "in_progress"
        self.check_unavailable = False
        if saved_at_ms is not None:
            self.saved_at_ms = saved_at_ms

    def skip(self, clock: int) -> None:
        self.status = "skipped"
        self.saved_at_ms = max(self.saved_at_ms or 0, clock)
        self.check_id = None
        self.check_deadline = None
        self.check_unavailable = False

    def restart(self, first_question_id: str, clock: int) -> None:
        self.status = "in_progress"
        self.saved_at_ms = max(self.saved_at_ms or 0, clock)
        self.current_question_id = first_question_id
        self.answers = {}
        self.check_id = None
        self.check_deadline = None
        self.check_unavailable = False

    def queue_check(self, answers: dict, last_question_id: str, deadline: datetime, clock: int) -> None:
        self.answers = answers
        self.current_question_id = last_question_id
        self.status = "checking"
        self.check_unavailable = False
        self.check_id = None
        self.check_deadline = deadline
        self.saved_at_ms = max(self.saved_at_ms or 0, clock)

    def can_claim(self, now: datetime) -> bool:
        return self.status == "checking" and self.check_deadline is not None and self.check_deadline <= now

    def claim(self, check_id: UUID, deadline: datetime) -> None:
        self.check_id = check_id
        self.check_deadline = deadline

    def complete_check(self, scores: dict[str, int]) -> None:
        self.scores = scores
        self.status = "completed"
        self.check_id = None
        self.check_deadline = None
        self.check_unavailable = False

    def release_check(self, *, requeue: bool, deadline: datetime | None) -> None:
        self.status = "checking" if requeue else "in_progress"
        self.check_id = None
        self.check_deadline = deadline
        self.check_unavailable = not requeue
