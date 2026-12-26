"""The shape of the JSON that goes in and out of the application endpoints."""

from datetime import date, datetime, timezone
from typing import Annotated

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    StringConstraints,
)

from app.models import Stage

RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def blank_to_none(value: str | None) -> str | None:
    return (value or "").strip() or None


def check_job_url(value: str | None) -> str | None:
    if value and not value.lower().startswith(("http://", "https://")):
        raise ValueError("Job link must start with http:// or https://")
    return value


def mark_as_utc(value: datetime) -> datetime:
    # The database returns times without a timezone. They were saved as UTC.
    return value.replace(tzinfo=timezone.utc)


OptionalText = Annotated[str | None, AfterValidator(blank_to_none)]
JobUrl = Annotated[OptionalText, AfterValidator(check_job_url)]
UtcDatetime = Annotated[datetime, AfterValidator(mark_as_utc)]


class ApplicationCreate(BaseModel):
    company: RequiredText
    role: RequiredText
    stage: Stage = Stage.WISHLIST
    job_url: JobUrl = None
    applied_date: date | None = None
    notes: OptionalText = None


class ApplicationUpdate(BaseModel):
    """Every field may be left out. company, role and stage may not be null."""

    company: RequiredText = None
    role: RequiredText = None
    stage: Stage = None
    job_url: JobUrl = None
    applied_date: date | None = None
    notes: OptionalText = None


class InterviewCreate(BaseModel):
    scheduled_at: AwareDatetime
    round: OptionalText = None
    notes: OptionalText = None


class InterviewUpdate(BaseModel):
    scheduled_at: AwareDatetime = None
    round: OptionalText = None
    notes: OptionalText = None


class InterviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scheduled_at: UtcDatetime
    round: str | None
    notes: str | None


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company: str
    role: str
    stage: Stage
    job_url: str | None
    applied_date: date | None
    notes: str | None
    interviews: list[InterviewResponse] = []
