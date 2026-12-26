"""Auth endpoints: check the input, call the service, turn errors into HTTP."""

from fastapi import APIRouter, HTTPException, status

from app.models import User
from app.routers.dependencies import CurrentUser, DbSession
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse, UserResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(data: SignupRequest, db: DbSession) -> TokenResponse:
    try:
        return TokenResponse(access_token=auth_service.signup(db, data))
    except auth_service.EmailAlreadyRegistered:
        raise HTTPException(status.HTTP_409_CONFLICT, "That email already has an account.")


@router.post("/login")
def login(data: LoginRequest, db: DbSession) -> TokenResponse:
    try:
        return TokenResponse(access_token=auth_service.login(db, data))
    except auth_service.InvalidCredentials:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password.")


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser) -> User:
    return user
