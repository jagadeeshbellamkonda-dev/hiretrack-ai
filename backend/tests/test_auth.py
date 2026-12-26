from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from app.core.config import get_settings
from app.models import User

ASHA = {"name": "Asha", "email": "asha@example.com", "password": "correct-horse"}


def sign_up(client, **changes):
    return client.post("/api/v1/auth/signup", json=ASHA | changes)


def log_in(client, email=ASHA["email"], password=ASHA["password"]):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def get_me(client, token):
    return client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})


def test_signup_returns_a_working_token(client):
    response = sign_up(client)
    assert response.status_code == 201
    me = get_me(client, response.json()["access_token"])
    assert me.json() == {"id": 1, "name": "Asha", "email": "asha@example.com"}


def test_password_is_stored_as_a_bcrypt_hash(client, db):
    sign_up(client)
    stored = db.scalar(select(User)).password_hash
    assert stored.startswith("$2b$")
    assert ASHA["password"] not in stored


def test_email_can_only_sign_up_once_in_any_case(client):
    sign_up(client)
    assert sign_up(client, email="ASHA@example.com").status_code == 409


def test_signup_rejects_bad_input(client):
    assert sign_up(client, name="   ").status_code == 422
    assert sign_up(client, email="not-an-email").status_code == 422
    assert sign_up(client, password="short").status_code == 422
    assert sign_up(client, password="x" * 73).status_code == 422


def test_login_ignores_email_case(client):
    sign_up(client)
    assert log_in(client, email="Asha@Example.com").status_code == 200


def test_wrong_password_and_unknown_email_look_the_same(client):
    sign_up(client)
    wrong_password = log_in(client, password="wrong-password")
    unknown_email = log_in(client, email="nobody@example.com")
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert log_in(client, password="x" * 100).status_code == 401


def test_me_needs_a_valid_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert get_me(client, "nonsense").status_code == 401


def test_expired_and_forged_tokens_are_rejected(client):
    sign_up(client)
    now = datetime.now(timezone.utc)
    expired = {"sub": "1", "exp": now - timedelta(minutes=1)}
    valid = {"sub": "1", "exp": now + timedelta(minutes=5)}
    secret = get_settings().jwt_secret
    assert get_me(client, jwt.encode(expired, secret, "HS256")).status_code == 401
    assert get_me(client, jwt.encode(valid, "x" * 32, "HS256")).status_code == 401
    assert get_me(client, jwt.encode(valid, secret, "HS256")).status_code == 200


def test_each_token_only_shows_its_own_user(client):
    sign_up(client)
    ravi = sign_up(client, name="Ravi", email="ravi@example.com").json()["access_token"]
    assert get_me(client, ravi).json()["name"] == "Ravi"
