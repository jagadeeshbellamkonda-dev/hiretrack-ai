"""The rules for resumes. Knows nothing about HTTP."""

from io import BytesIO

from pypdf import PdfReader
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Resume, User

MAX_CHARS = 15_000
MAX_PDF_BYTES = 5 * 1024 * 1024


class InvalidResume(Exception):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.status_code = status_code


def get_active(db: Session, user: User) -> Resume | None:
    return db.scalar(select(Resume).where(Resume.user_id == user.id, Resume.is_active))


def save(db: Session, user: User, content: str) -> Resume:
    content = content.strip()
    if not content:
        raise InvalidResume("The resume is empty.")
    if len(content) > MAX_CHARS:
        raise InvalidResume(
            f"The resume is {len(content):,} characters. The limit is {MAX_CHARS:,}."
        )
    # Both changes are saved by one commit, so there is always exactly one active resume.
    db.execute(update(Resume).where(Resume.user_id == user.id).values(is_active=False))
    resume = Resume(user_id=user.id, content=content, is_active=True)
    db.add(resume)
    db.commit()
    return resume


def save_pdf(db: Session, user: User, data: bytes) -> Resume:
    return save(db, user, _text_from_pdf(data))


def _text_from_pdf(data: bytes) -> str:
    if len(data) > MAX_PDF_BYTES:
        raise InvalidResume("The file is over 5 MB.", 413)
    # Judge by the contents, not the file name. PDFs carry this mark at the start.
    if b"%PDF-" not in data[:1024]:
        raise InvalidResume("That file is not a PDF.", 415)
    try:
        reader = PdfReader(BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:  # pypdf raises many kinds of error on damaged or locked files.
        raise InvalidResume(
            "Could not read that PDF. It may be damaged or password protected. "
            "Paste the text instead."
        ) from None
    # Drop characters that the database cannot store.
    text = text.replace("\x00", "").encode("utf-8", "ignore").decode()
    if not any(character.isalnum() for character in text):
        raise InvalidResume("That PDF has no readable text. Paste the text instead.")
    return text
