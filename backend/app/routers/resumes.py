"""Resume endpoints: check the input, call the service, turn errors into HTTP."""

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException, UploadFile, status

from app.models import Resume
from app.routers.dependencies import CurrentUser, DbSession
from app.schemas.resume import ResumeResponse, ResumeText
from app.services import resume_service

router = APIRouter(prefix="/resumes", tags=["resumes"])


@contextmanager
def resume_errors() -> Iterator[None]:
    try:
        yield
    except resume_service.InvalidResume as error:
        raise HTTPException(error.status_code, str(error))


@router.get("/active", response_model=ResumeResponse)
def active_resume(user: CurrentUser, db: DbSession) -> Resume:
    resume = resume_service.get_active(db, user)
    if resume is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "You have not saved a resume yet.")
    return resume


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ResumeResponse)
def save_text(data: ResumeText, user: CurrentUser, db: DbSession) -> Resume:
    with resume_errors():
        return resume_service.save(db, user, data.content)


@router.post("/pdf", status_code=status.HTTP_201_CREATED, response_model=ResumeResponse)
def upload_pdf(file: UploadFile, user: CurrentUser, db: DbSession) -> Resume:
    # One byte over the limit is enough to know it is too big.
    data = file.file.read(resume_service.MAX_PDF_BYTES + 1)
    with resume_errors():
        return resume_service.save_pdf(db, user, data)
