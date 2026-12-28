"""The rules for AI Resume Match. Knows nothing about HTTP or any AI provider."""

import re

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import ai
from app.core.config import get_settings
from app.models import Application, Match, Resume, Stage, User
from app.schemas.match import Bullet, MatchResponse, SaveMatch
from app.services import resume_service

MAX_CHARS = 15_000
# Matches 40, 2.5, 10,000 and 1,00,000.
NUMBER = re.compile(r"\d+(?:,\d{2,3})*(?:\.\d+)?")
NUMBER_WARNING = "Has a number that is not in your resume: {}. Check it before you use it."


class NotFound(Exception):
    """Missing, or owned by someone else."""


class NoActiveResume(Exception):
    pass


class InvalidJobDescription(Exception):
    pass


class AlreadySaved(Exception):
    pass


def create_match(db: Session, user: User, job_description: str) -> MatchResponse:
    resume = resume_service.get_active(db, user)
    if resume is None:
        raise NoActiveResume
    job_description = job_description.strip()
    if not job_description:
        raise InvalidJobDescription("Paste a job description first.")
    if len(job_description) > MAX_CHARS:
        raise InvalidJobDescription(
            f"The job description is {len(job_description):,} characters. "
            f"The limit is {MAX_CHARS:,}."
        )

    analysis = ai.analyze(resume.content, job_description)
    bullets = [bullet.strip() for bullet in analysis.bullets]
    skills = [skill for skill in analysis.skills if skill.name.strip()]
    if not skills or len(bullets) != 3 or not all(bullets):
        raise ai.AIError("The AI returned an incomplete answer. Please try again.")

    score, missing = score_skills(skills, resume.content)
    match = Match(
        user_id=user.id,
        resume_id=resume.id,
        job_description=job_description,
        fit_score=score,
        missing_skills=missing,
        suggested_bullets=bullets,
    )
    db.add(match)
    db.commit()
    response = _response(db, match)
    response.provider = get_settings().ai_provider
    return response


def get_match(db: Session, user: User, match_id: int) -> MatchResponse:
    return _response(db, _own_match(db, user, match_id))


def save_as_application(db: Session, user: User, match_id: int, data: SaveMatch) -> Application:
    match = _own_match(db, user, match_id)
    application = Application(
        user_id=user.id,
        match_id=match.id,
        company=data.company,
        role=data.role,
        stage=Stage.WISHLIST.value,
    )
    db.add(application)
    try:
        db.commit()
    except IntegrityError as error:
        # match_id is unique, so two clicks at once cannot both win.
        db.rollback()
        raise AlreadySaved from error
    return application


def score_skills(skills: list[ai.Skill], resume: str) -> tuple[int, list[str]]:
    """Return the score from 0 to 100 and the names of the missing skills."""
    resume_text = _normalise(resume)
    merged: dict[str, dict] = {}
    for skill in skills:
        entry = merged.setdefault(
            _normalise(skill.name),
            {"name": " ".join(skill.name.split()), "required": False, "matched": False},
        )
        evidence = _normalise(skill.evidence)
        entry["required"] |= skill.required
        # The model's "yes" counts only if its quote really is in the resume.
        entry["matched"] |= skill.in_resume and bool(evidence) and evidence in resume_text

    def weight(entry: dict) -> int:
        return 2 if entry["required"] else 1

    total = sum(weight(entry) for entry in merged.values())
    matched = sum(weight(entry) for entry in merged.values() if entry["matched"])
    score = (200 * matched + total) // (2 * total)  # Rounds halves up.
    missing = [entry["name"] for entry in merged.values() if not entry["matched"]]
    return score, missing


def _normalise(text: str) -> str:
    return " ".join(text.split()).casefold()


def _numbers(text: str) -> set[str]:
    return {number.replace(",", "") for number in NUMBER.findall(text)}


def _own_match(db: Session, user: User, match_id: int) -> Match:
    match = db.scalar(select(Match).where(Match.id == match_id, Match.user_id == user.id))
    if match is None:
        raise NotFound
    return match


def _response(db: Session, match: Match) -> MatchResponse:
    # Warnings are worked out each time, against the resume this match used.
    known = _numbers(db.get(Resume, match.resume_id).content)
    bullets = []
    for text in match.suggested_bullets:
        new = sorted(_numbers(text) - known)
        warning = NUMBER_WARNING.format(", ".join(new)) if new else None
        bullets.append(Bullet(text=text, warning=warning))
    return MatchResponse(
        id=match.id,
        fit_score=match.fit_score,
        missing_skills=match.missing_skills,
        bullets=bullets,
        application_id=db.scalar(select(Application.id).where(Application.match_id == match.id)),
    )
