"""The numbers on the dashboard. Knows nothing about HTTP."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Application, Interview, Stage, User
from app.schemas.dashboard import DashboardResponse, WeekInterview, WeekRange
from app.services.application_service import to_stored_utc

# REJECTED is not listed: it needs proof that the application was ever sent.
SENT_STAGES = {Stage.APPLIED, Stage.INTERVIEW, Stage.OFFER}
REPLY_STAGES = {Stage.INTERVIEW, Stage.OFFER, Stage.REJECTED}


def get_dashboard(db: Session, user: User, week: WeekRange) -> DashboardResponse:
    applications = db.scalars(select(Application).where(Application.user_id == user.id)).all()
    # A set, so an application with several interviews still counts once.
    interviewed = set(
        db.scalars(
            select(Interview.application_id)
            .join(Application, Interview.application_id == Application.id)
            .where(Application.user_id == user.id)
        )
    )

    stages = {stage: 0 for stage in Stage}
    sent = replies = 0
    for application in applications:
        stages[Stage(application.stage)] += 1
        if _was_sent(application, application.id in interviewed):
            sent += 1
            if application.stage in REPLY_STAGES or application.id in interviewed:
                replies += 1

    return DashboardResponse(
        stages=stages,
        sent=sent,
        replies=replies,
        response_rate=_percent(replies, sent),
        interviews=_interviews_between(db, user, week),
    )


def _was_sent(application: Application, has_interview: bool) -> bool:
    if application.stage == Stage.REJECTED:
        return application.applied_date is not None or has_interview
    return application.stage in SENT_STAGES


def _percent(part: int, whole: int) -> int | None:
    if whole == 0:
        return None
    # Whole-number maths that rounds halves up. round() would turn 12.5 into 12.
    return (200 * part + whole) // (2 * whole)


def _interviews_between(db: Session, user: User, week: WeekRange) -> list[WeekInterview]:
    rows = db.execute(
        select(Interview, Application)
        .join(Application, Interview.application_id == Application.id)
        .where(
            Application.user_id == user.id,
            Interview.scheduled_at >= to_stored_utc(week.start),
            Interview.scheduled_at < to_stored_utc(week.end),
        )
        .order_by(Interview.scheduled_at, Interview.id)
    )
    return [
        WeekInterview(
            id=interview.id,
            company=application.company,
            role=application.role,
            round=interview.round,
            scheduled_at=interview.scheduled_at,
        )
        for interview, application in rows
    ]
