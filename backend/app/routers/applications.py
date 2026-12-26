"""Application endpoints: check the input, call the service, turn errors into HTTP."""

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException, status

from app.models import Interview
from app.routers.dependencies import CurrentUser, DbSession
from app.schemas.application import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationUpdate,
    InterviewCreate,
    InterviewResponse,
    InterviewUpdate,
)
from app.services import application_service

router = APIRouter(prefix="/applications", tags=["applications"])


@contextmanager
def not_found_as_404() -> Iterator[None]:
    try:
        yield
    except application_service.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "That item no longer exists.")


@router.get("")
def list_applications(user: CurrentUser, db: DbSession) -> list[ApplicationResponse]:
    return application_service.list_applications(db, user)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_application(
    data: ApplicationCreate, user: CurrentUser, db: DbSession
) -> ApplicationResponse:
    return application_service.create_application(db, user, data)


@router.patch("/{application_id}")
def update_application(
    application_id: int, data: ApplicationUpdate, user: CurrentUser, db: DbSession
) -> ApplicationResponse:
    with not_found_as_404():
        return application_service.update_application(db, user, application_id, data)


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(application_id: int, user: CurrentUser, db: DbSession) -> None:
    with not_found_as_404():
        application_service.delete_application(db, user, application_id)


@router.post(
    "/{application_id}/interviews",
    status_code=status.HTTP_201_CREATED,
    response_model=InterviewResponse,
)
def add_interview(
    application_id: int, data: InterviewCreate, user: CurrentUser, db: DbSession
) -> Interview:
    with not_found_as_404():
        return application_service.add_interview(db, user, application_id, data)


@router.patch("/{application_id}/interviews/{interview_id}", response_model=InterviewResponse)
def update_interview(
    application_id: int,
    interview_id: int,
    data: InterviewUpdate,
    user: CurrentUser,
    db: DbSession,
) -> Interview:
    with not_found_as_404():
        return application_service.update_interview(db, user, application_id, interview_id, data)


@router.delete(
    "/{application_id}/interviews/{interview_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_interview(
    application_id: int, interview_id: int, user: CurrentUser, db: DbSession
) -> None:
    with not_found_as_404():
        application_service.delete_interview(db, user, application_id, interview_id)
