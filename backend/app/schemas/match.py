"""The shape of the JSON that goes in and out of the match endpoints."""

from pydantic import BaseModel

from app.schemas.application import RequiredText


class MatchCreate(BaseModel):
    job_description: str


class SaveMatch(BaseModel):
    company: RequiredText
    role: RequiredText


class Bullet(BaseModel):
    text: str
    warning: str | None


class MatchResponse(BaseModel):
    id: int
    fit_score: int
    missing_skills: list[str]
    bullets: list[Bullet]
    # Known only when the match is made. The database has no column for it.
    provider: str | None = None
    # Set once the match has been saved as an application.
    application_id: int | None = None
