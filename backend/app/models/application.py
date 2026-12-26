from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Stage(StrEnum):
    WISHLIST = "WISHLIST"
    APPLIED = "APPLIED"
    INTERVIEW = "INTERVIEW"
    OFFER = "OFFER"
    REJECTED = "REJECTED"


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        CheckConstraint(
            "stage IN ('WISHLIST', 'APPLIED', 'INTERVIEW', 'OFFER', 'REJECTED')",
            name="valid_stage",
        ),
        # Also serves lookups by user_id alone, because user_id comes first.
        Index("ix_applications_user_id_stage", "user_id", "stage"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # Unique, because a match can be saved as one application only.
    match_id: Mapped[int | None] = mapped_column(
        ForeignKey("matches.id", ondelete="SET NULL"), unique=True
    )
    company: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(Text)
    stage: Mapped[str] = mapped_column(
        Text, default=Stage.WISHLIST.value, server_default=Stage.WISHLIST.value
    )
    job_url: Mapped[str | None] = mapped_column(Text)
    applied_date: Mapped[date | None]
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
