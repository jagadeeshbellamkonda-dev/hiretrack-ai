from datetime import datetime

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app.models import Application, Interview, Match, Resume, User


@pytest.fixture
def user(db):
    """A user with one row in every other table."""
    user = User(name="Asha", email="asha@example.com", password_hash="hash")
    db.add(user)
    db.flush()
    resume = Resume(user_id=user.id, content="Python developer")
    db.add(resume)
    db.flush()
    match = Match(
        user_id=user.id,
        resume_id=resume.id,
        job_description="FastAPI role",
        fit_score=80,
        missing_skills=["Docker"],
        suggested_bullets=["a", "b", "c"],
    )
    db.add(match)
    db.flush()
    application = Application(user_id=user.id, match_id=match.id, company="Acme", role="Dev")
    db.add(application)
    db.flush()
    db.add(Interview(application_id=application.id, scheduled_at=datetime(2027, 1, 5, 10)))
    db.commit()
    return user


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def test_the_five_tables_exist(db):
    assert set(inspect(db.get_bind()).get_table_names()) == {
        "users", "resumes", "matches", "applications", "interviews",
    }


def test_defaults(db, user):
    assert db.scalar(select(Application)).stage == "WISHLIST"
    assert db.scalar(select(Resume)).is_active is False
    assert db.scalar(select(Match)).missing_skills == ["Docker"]


def test_deleting_an_application_deletes_its_interviews(db, user):
    db.delete(db.scalar(select(Application)))
    db.commit()
    assert count(db, Interview) == 0
    assert count(db, Match) == 1


def test_deleting_a_user_deletes_everything_they_own(db, user):
    db.delete(user)
    db.commit()
    for model in (Resume, Match, Application, Interview):
        assert count(db, model) == 0


def test_database_rejects_an_unknown_stage(db, user):
    db.add(Application(user_id=user.id, company="Acme", role="Dev", stage="MAYBE"))
    with pytest.raises(IntegrityError):
        db.commit()
