import re
from uuid import UUID, uuid4

from sqlalchemy import Boolean, ForeignKey, Integer, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.audience import Audience
from app.database import Base
from app.mentors.matching import (
    AUDIENCE_MATCH_SCORE,
    CATEGORY_TERMS,
    INDUSTRY_MATCH_SCORE,
    MAX_REQUEST_MATCH_SCORE,
    MIN_REQUEST_TERM_LENGTH,
    STAGE_MATCH_SCORE,
)


class Mentor(Base):
    __tablename__ = "mentors"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True
    )
    stable_key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    headline: Mapped[str] = mapped_column(String(300))
    about: Mapped[str]
    experience_label: Mapped[str] = mapped_column(String(100))
    experience_anchor_year: Mapped[int] = mapped_column(Integer)
    industry_codes: Mapped[list[str]] = mapped_column(JSONB)
    project_stage_codes: Mapped[list[str]] = mapped_column(JSONB)
    help_topics: Mapped[list[str]] = mapped_column(JSONB)
    meeting_format: Mapped[str] = mapped_column(String(32))
    bio_sources: Mapped[list[str]] = mapped_column(JSONB)
    portrait_url: Mapped[str] = mapped_column(String(500))
    contacts: Mapped[dict] = mapped_column(JSONB, default=dict)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)
    accepts_demo_applications: Mapped[bool] = mapped_column(Boolean, default=True)
    showcase_login: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    def match_score(self, project: dict) -> int:
        """Score this mentor's relevance to a project for ranking."""
        score = 0
        if project.get("industry") in (self.industry_codes or []):
            score += INDUSTRY_MATCH_SCORE
        if project.get("stage") in (self.project_stage_codes or []):
            score += STAGE_MATCH_SCORE

        category = project.get("project_audience")
        if isinstance(category, Audience):
            category = category.value
        profile_text = " ".join(
            [self.headline or "", self.about or "", *(self.help_topics or [])]
        ).casefold()
        if any(term in profile_text for term in CATEGORY_TERMS.get(category, ())):
            score += AUDIENCE_MATCH_SCORE

        request_text = " ".join(
            str(project.get(field) or "")
            for field in ("mentor_request", "problem", "solution_benefit")
        ).casefold()
        request_terms = {
            term for term in re.findall(r"[\w-]+", request_text)
            if len(term) >= MIN_REQUEST_TERM_LENGTH
        }
        expertise_text = " ".join([self.headline or "", *(self.help_topics or [])]).casefold()
        score += min(MAX_REQUEST_MATCH_SCORE, sum(term in expertise_text for term in request_terms))
        return score
