"""Loads a made-up account to try the app with. Run from backend: python -m app.demo

All companies and people here are invented. This file must never import app.ai.
"""

import argparse
from datetime import date, datetime, time, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Application, Interview, Match, Resume, Stage, User
from app.services.application_service import fill_applied_date, to_stored_utc

NAME = "Demo User"
EMAIL = "demo@example.com"
PASSWORD = "demo-password-123"  # Public on purpose. For local use only.

RESUME = """Demo User
Software developer (made-up resume)

Skills: Python, FastAPI, SQL, React, Git

Experience
Developer, Lanternfield Labs
- Built a booking API in Python and FastAPI used by 3 internal teams.
- Wrote SQL reports that replaced a weekly spreadsheet.

Education
B.Sc. Computer Science, Northbridge College"""

# Interviews are (days from this week's Monday, hour, round, notes). Days 0 and 6
# are this Monday and Sunday, so they are in the current week on any day.
# applied is how many days ago the application was sent.
APPLICATIONS = [
    {"company": "Bluepeak Software", "role": "Backend Developer", "stage": Stage.WISHLIST,
     "notes": "Friend Mira Solen works here."},
    {"company": "Quillstone", "role": "Python Developer", "stage": Stage.WISHLIST},
    {"company": "Harbor & Finch", "role": "Full Stack Developer", "stage": Stage.APPLIED,
     "applied": 3, "notes": "Sent with a short cover letter."},
    {"company": "Copperleaf Analytics", "role": "Data Engineer", "stage": Stage.APPLIED,
     "applied": 9},
    # No date given: the normal rule fills in today.
    {"company": "Nimbus Orchard", "role": "API Developer", "stage": Stage.APPLIED},
    {"company": "Ferncrest Systems", "role": "Software Engineer", "stage": Stage.INTERVIEW,
     "applied": 20, "notes": "Recruiter is Tobin Vale.",
     "interviews": [(-6, 11, "Phone screen", "Went well."),
                    (0, 9, "Technical", "Revise SQL joins.")]},
    {"company": "Marigold Health", "role": "Backend Engineer", "stage": Stage.INTERVIEW,
     "applied": 16, "interviews": [(6, 18, "Hiring manager", "Prepare two questions.")]},
    {"company": "Tidewater Games", "role": "Platform Developer", "stage": Stage.OFFER,
     "applied": 35, "notes": "Offer received. Reply soon.",
     "interviews": [(-14, 15, "Final", None)]},
    {"company": "Ashgrove Logistics", "role": "Developer", "stage": Stage.REJECTED,
     "applied": 30, "notes": "Position was filled internally."},
    {"company": "Pinewheel Media", "role": "Web Developer", "stage": Stage.REJECTED,
     "applied": 28, "interviews": [(-13, 14, "Technical", None)]},
]


class DemoExists(Exception):
    pass


def seed(db: Session, *, reset: bool = False, now: datetime | None = None) -> None:
    """Create the demo user's data. `now` is your local time."""
    now = now or datetime.now()
    user = db.scalar(select(User).where(User.email == EMAIL))
    if user is not None and not reset:
        raise DemoExists
    try:
        if user is None:
            user = User(name=NAME, email=EMAIL, password_hash=hash_password(PASSWORD))
            db.add(user)
            db.flush()
        else:
            # Only this user's rows. Interviews go with their applications.
            for model in (Application, Match, Resume):
                db.execute(delete(model).where(model.user_id == user.id))
            user.name = NAME
            user.password_hash = hash_password(PASSWORD)
        _add_data(db, user, now.date())
        db.commit()  # One commit, so it all happens or none of it does.
    except Exception:
        db.rollback()
        raise


def _add_data(db: Session, user: User, today: date) -> None:
    monday = today - timedelta(days=today.weekday())
    db.add(Resume(user_id=user.id, content=RESUME, is_active=True))
    for spec in APPLICATIONS:
        applied = spec.get("applied")
        application = Application(
            user_id=user.id,
            company=spec["company"],
            role=spec["role"],
            stage=spec["stage"].value,
            notes=spec.get("notes"),
            applied_date=today - timedelta(days=applied) if applied else None,
        )
        fill_applied_date(application, previous_stage=None)
        db.add(application)
        db.flush()  # Gives the application its id.
        for days, hour, round_name, notes in spec.get("interviews", []):
            local = datetime.combine(monday + timedelta(days=days), time(hour))
            db.add(
                Interview(
                    application_id=application.id,
                    scheduled_at=to_stored_utc(local),  # Reads it as your local time.
                    round=round_name,
                    notes=notes,
                )
            )


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.demo", description="Load demo data.")
    parser.add_argument("--reset", action="store_true", help="replace the demo user's data")
    options = parser.parse_args(arguments)

    Base.metadata.create_all(engine)  # In case the app has never been started.
    with SessionLocal() as db:
        try:
            seed(db, reset=options.reset)
        except DemoExists:
            print(f"{EMAIL} already exists, so nothing was changed.")
            print("To replace its data, run: python -m app.demo --reset")
            return 1
    print("Demo data is ready. Log in with:")
    print(f"  Email:    {EMAIL}")
    print(f"  Password: {PASSWORD}")
    print("This password is public. Use the demo user on your own computer only.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
