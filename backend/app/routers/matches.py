"""Match endpoints: check the input, call the service, turn errors into HTTP."""

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException, status

from app.ai import AIError
from app.models import Application
from app.routers.dependencies import CurrentUser, DbSession
from app.schemas.application import ApplicationResponse
from app.schemas.match import MatchCreate, MatchResponse, SaveMatch
from app.services import match_service

router = APIRouter(prefix="/matches", tags=["matches"])


@contextmanager
def match_errors() -> Iterator[None]:
    try:
        yield
    except match_service.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "That match does not exist.")
    except match_service.NoActiveResume:
        raise HTTPException(status.HTTP_409_CONFLICT, "Save your resume first.")
    except match_service.AlreadySaved:
        raise HTTPException(status.HTTP_409_CONFLICT, "This match is already on your board.")
    except match_service.InvalidJobDescription as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error))
    except AIError as error:
        raise HTTPException(error.status_code, str(error))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_match(data: MatchCreate, user: CurrentUser, db: DbSession) -> MatchResponse:
    with match_errors():
        return match_service.create_match(db, user, data.job_description)


@router.get("/{match_id}")
def get_match(match_id: int, user: CurrentUser, db: DbSession) -> MatchResponse:
    with match_errors():
        return match_service.get_match(db, user, match_id)


@router.post(
    "/{match_id}/application",
    status_code=status.HTTP_201_CREATED,
    response_model=ApplicationResponse,
)
def save_as_application(
    match_id: int, data: SaveMatch, user: CurrentUser, db: DbSession
) -> Application:
    with match_errors():
        return match_service.save_as_application(db, user, match_id, data)
