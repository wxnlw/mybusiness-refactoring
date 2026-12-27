from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AccompanimentPlan(Base):
    __tablename__ = "accompaniment_plans"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), unique=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AccompanimentTask(Base):
    __tablename__ = "accompaniment_tasks"
    __table_args__ = (
        UniqueConstraint("plan_id", "position"),
        CheckConstraint(
            "status IN ('todo','submitted','revision_requested','accepted')",
            name="ck_accompaniment_task_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("accompaniment_plans.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    condition: Mapped[str] = mapped_column(Text)
    criteria: Mapped[list[str]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(24), default="todo")
    current_submission_id: Mapped[UUID | None] = mapped_column(
        ForeignKey(
            "accompaniment_submissions.id", use_alter=True, name="fk_task_current_submission"
        )
    )


class AccompanimentAttachment(Base):
    __tablename__ = "accompaniment_attachments"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(64))
    size: Mapped[int] = mapped_column(Integer)
    storage_key: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TaskDraft(Base):
    __tablename__ = "accompaniment_task_drafts"

    task_id: Mapped[UUID] = mapped_column(
        ForeignKey("accompaniment_tasks.id", ondelete="CASCADE"), primary_key=True
    )
    text: Mapped[str] = mapped_column(Text, default="")
    attachment_id: Mapped[UUID | None] = mapped_column(ForeignKey("accompaniment_attachments.id"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    saved_at_ms: Mapped[int | None] = mapped_column(BigInteger)
    file_saved_at_ms: Mapped[int | None] = mapped_column(BigInteger)

    @staticmethod
    def _is_current(incoming: int | None, saved: int | None) -> bool:
        return incoming is None or saved is None or incoming > saved

    def accepts_file_update(self, saved_at_ms: int | None) -> bool:
        return self._is_current(saved_at_ms, self.file_saved_at_ms)

    def update_text(self, text: str | None, saved_at_ms: int | None, now: datetime) -> None:
        if text is not None and self._is_current(saved_at_ms, self.saved_at_ms):
            self.text = text
            if saved_at_ms is not None:
                self.saved_at_ms = saved_at_ms
            self.updated_at = now

    def update_attachment(
        self, attachment_id: UUID | None, saved_at_ms: int | None, now: datetime
    ) -> None:
        if self.accepts_file_update(saved_at_ms):
            self.attachment_id = attachment_id
            if saved_at_ms is not None:
                self.file_saved_at_ms = saved_at_ms
            self.updated_at = now

    def clear_after_submission(self, clock: int, now: datetime) -> None:
        self.text = ""
        self.attachment_id = None
        self.updated_at = now
        self.saved_at_ms = max(self.saved_at_ms or 0, clock)
        self.file_saved_at_ms = max(self.file_saved_at_ms or 0, clock)

    def restore_submission(self, text: str, attachment_id: UUID | None, now: datetime) -> None:
        self.text = text
        self.attachment_id = attachment_id
        self.updated_at = now


class StaleSubmission(Exception):
    pass


class RevisionCommentRequired(Exception):
    pass


class TaskSubmission(Base):
    __tablename__ = "accompaniment_submissions"
    __table_args__ = (
        UniqueConstraint("task_id", "number"),
        UniqueConstraint("task_id", "request_key"),
        CheckConstraint(
            "status IN ('submitted','revision_requested','accepted')",
            name="ck_accompaniment_submission_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    task_id: Mapped[UUID] = mapped_column(
        ForeignKey("accompaniment_tasks.id", ondelete="CASCADE"), index=True
    )
    number: Mapped[int] = mapped_column(Integer)
    request_key: Mapped[str] = mapped_column(String(128))
    text: Mapped[str] = mapped_column(Text)
    attachment_id: Mapped[UUID | None] = mapped_column(ForeignKey("accompaniment_attachments.id"))
    status: Mapped[str] = mapped_column(String(24), default="submitted")
    decision_comment: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def apply_decision(
        self, task: AccompanimentTask, decision: str, comment: str | None
    ) -> None:
        if (
            task.current_submission_id != self.id
            or task.status != "submitted"
            or self.status != "submitted"
        ):
            raise StaleSubmission
        if decision == "revision_requested" and not (comment or "").strip():
            raise RevisionCommentRequired
        if decision == "accept":
            task.status = self.status = "accepted"
            self.decision_comment = comment.strip() if comment and comment.strip() else None
        else:
            task.status = self.status = "revision_requested"
            self.decision_comment = comment.strip()


class ProjectMeeting(Base):
    __tablename__ = "accompaniment_meetings"

    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(200))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    url: Mapped[str] = mapped_column(String(2000))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
