import os

# Set before the app is imported, so tests never touch your real .env or database.
os.environ["JWT_SECRET"] = "test-secret-that-is-at-least-32-characters"
os.environ["DATABASE_URL"] = "sqlite://"
# Environment variables win over .env, so tests never use a real AI provider.
os.environ["AI_PROVIDER"] = "fake"
os.environ["AI_MODEL"] = ""
os.environ["OLLAMA_HOST"] = "http://ollama.invalid"
os.environ["ANTHROPIC_API_KEY"] = ""

import anthropic
import ollama
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import build_engine, get_db
from app.main import app


@pytest.fixture(autouse=True)
def no_real_ai(monkeypatch):
    """A second guard: building a real AI client fails unless a test replaces it."""

    def blocked(*args, **kwargs):
        raise AssertionError("A test tried to use a real AI client")

    monkeypatch.setattr(anthropic, "Anthropic", blocked)
    monkeypatch.setattr(ollama, "Client", blocked)


@pytest.fixture
def db():
    """A fresh in-memory database for each test."""
    engine = build_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def _new_user(client, email):
    """Sign up and return the headers that log this user in."""
    details = {"name": "Test", "email": email, "password": "correct-horse"}
    token = client.post("/api/v1/auth/signup", json=details).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def asha(client):
    return _new_user(client, "asha@example.com")


@pytest.fixture
def ravi(client):
    return _new_user(client, "ravi@example.com")
