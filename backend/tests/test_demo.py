"""The demo command, on a temporary database only."""

import subprocess
import sys
from datetime import datetime, time, timedelta
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app import ai, demo
from app.core.config import get_settings
from app.models import Application, Interview, Match, Resume, User
from app.schemas.dashboard import WeekRange
from app.services.dashboard_service import get_dashboard


def demo_user(db):
    return db.scalar(select(User).where(User.email == demo.EMAIL))


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def dashboard_for(db, now):
    """The demo user's dashboard for the local week that contains `now`."""
    monday = now.date() - timedelta(days=now.weekday())
    week = WeekRange(
        start=datetime.combine(monday, time()).astimezone(),
        end=datetime.combine(monday + timedelta(days=7), time()).astimezone(),
    )
    return get_dashboard(db, demo_user(db), week)


def everything_of(db, user_id):
    """Every column of every row that belongs to a user."""
    queries = [
        select(User.__table__).where(User.id == user_id),
        select(Resume.__table__).where(Resume.user_id == user_id),
        select(Match.__table__).where(Match.user_id == user_id),
        select(Application.__table__).where(Application.user_id == user_id),
        select(Interview.__table__)
        .join(Application.__table__)
        .where(Application.user_id == user_id),
    ]
    return [db.execute(query).all() for query in queries]


def add_match(db, user):
    resume = db.scalar(select(Resume).where(Resume.user_id == user.id))
    match = Match(
        user_id=user.id, resume_id=resume.id, job_description="A job", fit_score=50,
        missing_skills=[], suggested_bullets=["a", "b", "c"],
    )
    db.add(match)
    db.commit()


@pytest.fixture
def other_user(db):
    user = User(name="Ravi", email="ravi@example.com", password_hash="hash")
    db.add(user)
    db.flush()
    db.add(Resume(user_id=user.id, content="Ravi's resume", is_active=True))
    application = Application(user_id=user.id, company="Acme", role="Dev")
    db.add(application)
    db.flush()
    db.add(Interview(application_id=application.id, scheduled_at=datetime(2027, 1, 5)))
    db.commit()
    add_match(db, user)
    return user.id


def test_the_demo_data(db):
    now = datetime.now()
    demo.seed(db, now=now)

    body = dashboard_for(db, now)
    assert body.stages == {
        "WISHLIST": 2, "APPLIED": 3, "INTERVIEW": 2, "OFFER": 1, "REJECTED": 2,
    }
    assert (body.sent, body.replies, body.response_rate) == (8, 5, 63)
    assert count(db, Resume) == 1
    assert count(db, Match) == 0
    applications = db.scalars(select(Application)).all()
    assert len(applications) == 10
    assert any(item.notes for item in applications)
    # Every application that was sent has a date; the wishlist has none.
    for item in applications:
        assert (item.applied_date is None) == (item.stage == "WISHLIST")


# Monday 00:00 to Sunday 23:59, and the weeks around the usual clock changes.
@pytest.mark.parametrize(
    "now",
    [datetime(2027, 1, 4) + timedelta(days=day) for day in range(7)]
    + [datetime(2027, 1, 10, 23, 59), datetime(2027, 3, 28, 12), datetime(2027, 10, 31, 12)],
    ids=str,
)
def test_two_interviews_are_always_in_the_current_week(db, now):
    demo.seed(db, now=now)
    assert len(dashboard_for(db, now).interviews) >= 2


def test_the_printed_password_logs_in(client, db):
    demo.seed(db)
    details = {"email": demo.EMAIL, "password": demo.PASSWORD}
    assert client.post("/api/v1/auth/login", json=details).status_code == 200


def test_running_twice_changes_nothing(db):
    demo.seed(db)
    before = everything_of(db, demo_user(db).id)
    with pytest.raises(demo.DemoExists):
        demo.seed(db)
    assert everything_of(db, demo_user(db).id) == before


def test_reset_replaces_only_the_demo_users_data(db, other_user):
    demo.seed(db)
    user_id = demo_user(db).id
    add_match(db, demo_user(db))  # Like a match run live.
    db.add(Application(user_id=user_id, company="Added later", role="Dev"))
    db.commit()
    before = everything_of(db, other_user)

    demo.seed(db, reset=True)

    assert everything_of(db, other_user) == before
    assert demo_user(db).id == user_id
    mine = everything_of(db, user_id)
    assert [len(rows) for rows in mine] == [1, 1, 0, 10, 5]
    assert "Added later" not in str(mine)


def test_a_failed_reset_changes_nothing(db, monkeypatch):
    demo.seed(db)
    before = everything_of(db, demo_user(db).id)

    def fail(*args, **kwargs):
        raise RuntimeError("stopped half way")

    monkeypatch.setattr(demo, "fill_applied_date", fail)
    with pytest.raises(RuntimeError):
        demo.seed(db, reset=True)
    assert everything_of(db, demo_user(db).id) == before


def test_the_command_prints_the_login_and_protects_existing_data(db, monkeypatch, capsys):
    monkeypatch.setattr(demo, "engine", db.get_bind())
    monkeypatch.setattr(demo, "SessionLocal", sessionmaker(bind=db.get_bind()))

    assert demo.main([]) == 0
    assert demo.PASSWORD in capsys.readouterr().out
    assert demo.main([]) == 1
    assert "--reset" in capsys.readouterr().out
    assert demo.main(["--reset"]) == 0
    assert count(db, User) == 1


def test_the_demo_never_uses_ai(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "ai_provider", "claude")

    def fail(*args):
        raise AssertionError("The demo called the AI")

    monkeypatch.setattr(ai, "analyze", fail)
    demo.seed(db)

    # In a fresh Python, importing the demo must not even load the AI code.
    check = "import sys, app.demo; assert 'app.ai' not in sys.modules"
    backend = Path(__file__).parents[1]
    assert subprocess.run([sys.executable, "-c", check], cwd=backend).returncode == 0
