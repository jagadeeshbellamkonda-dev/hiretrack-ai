from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Match(Base):
    """One AI comparison of a resume with a job description."""

    __tablename__ = "matches"
    __table_args__ = (CheckConstraint("fit_score BETWEEN 0 AND 100", name="fit_score_range"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"))
    job_description: Mapped[str] = mapped_column(Text)
    fit_score: Mapped[int]
    # Lists of strings. SQLite stores them as JSON text.
    missing_skills: Mapped[list[str]] = mapped_column(JSON)
    suggested_bullets: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
