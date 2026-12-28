from io import BytesIO

import pytest
from pypdf import PdfWriter
from sqlalchemy import select

from app.models import Resume
from app.services import resume_service

URL = "/api/v1/resumes"


def make_pdf(text: str) -> bytes:
    """A tiny one-page PDF that contains the text."""
    stream = f"BT /F1 12 Tf 50 700 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    table = b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    return pdf + b"xref\n0 %d\n0000000000 65535 f \n%strailer\n<< /Size %d /Root 1 0 R >>\n" % (
        len(objects) + 1, table, len(objects) + 1
    ) + b"startxref\n%d\n%%%%EOF" % len(pdf)


def writer_pdf(password=None) -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    if password:
        writer.encrypt(password)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def save(client, headers, content="Python developer"):
    return client.post(URL, json={"content": content}, headers=headers)


def upload(client, headers, data, name="resume.pdf"):
    files = {"file": (name, data, "application/pdf")}
    return client.post(f"{URL}/pdf", files=files, headers=headers)


def active(client, headers):
    return client.get(f"{URL}/active", headers=headers)


def test_save_pasted_text(client, asha):
    assert active(client, asha).status_code == 404
    assert save(client, asha, "  Python developer \n").status_code == 201
    assert active(client, asha).json()["content"] == "Python developer"


def test_a_new_resume_is_the_only_active_one_and_old_rows_stay(client, db, asha, ravi):
    save(client, ravi, "Ravi")
    save(client, asha, "First")
    save(client, asha, "Second")

    rows = db.scalars(select(Resume).order_by(Resume.id)).all()
    assert [(row.content, row.is_active) for row in rows] == [
        ("Ravi", True), ("First", False), ("Second", True),
    ]


def test_a_failed_save_keeps_the_old_resume_active(client, db, asha, monkeypatch):
    save(client, asha, "First")

    def fail():
        db.flush()  # Send both changes to the database, then fail before the commit.
        db.rollback()
        raise RuntimeError("disk full")

    monkeypatch.setattr(db, "commit", fail)
    with pytest.raises(RuntimeError):
        save(client, asha, "Second")

    assert active(client, asha).json()["content"] == "First"


def test_upload_a_pdf(client, asha):
    response = upload(client, asha, make_pdf("Python and SQL developer"))
    assert response.status_code == 201
    assert response.json()["content"] == "Python and SQL developer"
    assert active(client, asha).json() == response.json()


def test_a_file_over_5_mb_is_refused(client, asha):
    too_big = make_pdf("Python") + b"0" * resume_service.MAX_PDF_BYTES
    response = upload(client, asha, too_big)
    assert response.status_code == 413
    assert "5 MB" in response.json()["detail"]


def test_a_file_that_is_not_a_pdf_is_refused_whatever_its_name(client, asha):
    response = upload(client, asha, b"just some text", name="resume.pdf")
    assert response.status_code == 415
    assert active(client, asha).status_code == 404


@pytest.mark.parametrize(
    "data", [writer_pdf(), writer_pdf("secret"), b"%PDF-1.4 broken"],
    ids=["no text", "password", "damaged"],
)
def test_a_pdf_without_readable_text_is_refused(client, asha, data):
    response = upload(client, asha, data)
    assert response.status_code == 422
    assert "aste the text" in response.json()["detail"]


def test_length_limit(client, asha):
    assert save(client, asha, "x" * 15_000).status_code == 201
    response = save(client, asha, "x" * 15_001)
    assert response.status_code == 422
    assert "15,000" in response.json()["detail"]
    assert upload(client, asha, make_pdf("x" * 15_001)).status_code == 422


def test_a_blank_resume_is_refused(client, asha):
    assert save(client, asha, "  \n ").status_code == 422


def test_resumes_are_private(client, asha, ravi):
    save(client, asha)
    assert active(client, ravi).status_code == 404
    assert active(client, {}).status_code == 401
    assert save(client, {}).status_code == 401
    assert upload(client, {}, make_pdf("x")).status_code == 401
