"""The database connection, and one session per request."""

from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def build_engine(database_url: str, **options) -> Engine:
    is_sqlite = database_url.startswith("sqlite")
    if is_sqlite:
        # FastAPI may use a session from more than one worker thread.
        options.setdefault("connect_args", {"check_same_thread": False})

    # Keeps saved values, such as resume text, out of database error messages.
    new_engine = create_engine(database_url, hide_parameters=True, **options)

    if is_sqlite:
        # SQLite ignores foreign keys (and so ON DELETE CASCADE) unless each
        # connection turns them on.
        @event.listens_for(new_engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys = ON")

    return new_engine


engine = build_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine)


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db
