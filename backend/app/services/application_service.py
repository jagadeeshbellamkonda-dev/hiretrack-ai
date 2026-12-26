"""The rules for applications and their interviews. Knows nothing about HTTP."""

from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Application, Interview, Stage, User
from app.schemas.application import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationUpdate,
    InterviewCreate,
    InterviewResponse,
    InterviewUpdate,
)


class NotFound(Exception):
    """Missing, or owned by someone else. Callers cannot tell which."""


def list_applications(db: Session, user: User) -> list[ApplicationResponse]:
    applications = db.scalars(
        select(Application)
        .where(Application.user_id == user.id)
        .order_by(Application.created_at, Application.id)
    ).all()
    # One query for all interviews, instead of one per application.
    interviews = db.scalars(
        select(Interview)
        .join(Application, Interview.application_id == Application.id)
        .where(Application.user_id == user.id)
        .order_by(Interview.scheduled_at, Interview.id)
    ).all()
    by_application: dict[int, list[Interview]] = {}
    for interview in interviews:
        by_application.setdefault(interview.application_id, []).append(interview)
    return [_response(item, by_application.get(item.id, [])) for item in applications]


def create_application(db: Session, user: User, data: ApplicationCreate) -> ApplicationResponse:
    application = Application(user_id=user.id, **data.model_dump())
    _fill_applied_date(application, previous_stage=None)
    db.add(application)
    db.commit()
    return _response(application, [])


def update_application(
    db: Session, user: User, application_id: int, data: ApplicationUpdate
) -> ApplicationResponse:
    application = _own_application(db, user, application_id)
    previous_stage = application.stage
    # Only the fields that were sent. The others keep their values.
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(application, field, value)
    _fill_applied_date(application, previous_stage)
    db.commit()
    interviews = db.scalars(
        select(Interview)
        .where(Interview.application_id == application.id)
        .order_by(Interview.scheduled_at, Interview.id)
    ).all()
    return _response(application, interviews)


def delete_application(db: Session, user: User, application_id: int) -> None:
    # The database deletes the interviews with it (ON DELETE CASCADE).
    db.delete(_own_application(db, user, application_id))
    db.commit()


def add_interview(
    db: Session, user: User, application_id: int, data: InterviewCreate
) -> Interview:
    application = _own_application(db, user, application_id)
    values = data.model_dump()
    values["scheduled_at"] = _to_stored_utc(data.scheduled_at)
    interview = Interview(application_id=application.id, **values)
    db.add(interview)
    db.commit()
    return interview


def update_interview(
    db: Session, user: User, application_id: int, interview_id: int, data: InterviewUpdate
) -> Interview:
    interview = _own_interview(db, user, application_id, interview_id)
    changes = data.model_dump(exclude_unset=True)
    if "scheduled_at" in changes:
        changes["scheduled_at"] = _to_stored_utc(changes["scheduled_at"])
    for field, value in changes.items():
        setattr(interview, field, value)
    db.commit()
    return interview


def delete_interview(db: Session, user: User, application_id: int, interview_id: int) -> None:
    db.delete(_own_interview(db, user, application_id, interview_id))
    db.commit()


def _own_application(db: Session, user: User, application_id: int) -> Application:
    application = db.scalar(
        select(Application).where(
            Application.id == application_id, Application.user_id == user.id
        )
    )
    if application is None:
        raise NotFound
    return application


def _own_interview(db: Session, user: User, application_id: int, interview_id: int) -> Interview:
    application = _own_application(db, user, application_id)
    interview = db.scalar(
        select(Interview).where(
            Interview.id == interview_id, Interview.application_id == application.id
        )
    )
    if interview is None:
        raise NotFound
    return interview


def _fill_applied_date(application: Application, previous_stage: str | None) -> None:
    entered_applied = application.stage == Stage.APPLIED and previous_stage != Stage.APPLIED
    if entered_applied and application.applied_date is None:
        application.applied_date = date.today()


def _to_stored_utc(value: datetime) -> datetime:
    # SQLite drops timezones, so convert to UTC first and store it without one.
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _response(application: Application, interviews: list[Interview]) -> ApplicationResponse:
    response = ApplicationResponse.model_validate(application)
    response.interviews = [InterviewResponse.model_validate(item) for item in interviews]
    return response
