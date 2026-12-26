"""The rules for signing up and logging in. Knows nothing about HTTP."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.schemas.auth import LoginRequest, SignupRequest

# Checked when the email is unknown, so that login takes the same time either
# way and does not reveal which emails have accounts.
_DUMMY_HASH = hash_password("no-such-user")


class EmailAlreadyRegistered(Exception):
    pass


class InvalidCredentials(Exception):
    pass


def signup(db: Session, data: SignupRequest) -> str:
    """Create the account and return a login token."""
    user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        # The unique column decides, so two signups at once cannot both win.
        db.rollback()
        raise EmailAlreadyRegistered from error
    return create_access_token(user.id)


def login(db: Session, data: LoginRequest) -> str:
    """Check the password and return a login token."""
    user = db.scalar(select(User).where(User.email == data.email))
    password_ok = verify_password(data.password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok:
        raise InvalidCredentials
    return create_access_token(user.id)
