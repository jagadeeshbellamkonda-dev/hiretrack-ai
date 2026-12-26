from datetime import date, datetime

import pytest
from sqlalchemy import select

from app.models import Application, Interview

URL = "/api/v1/applications"
WHEN = "2027-01-05T15:30:00+05:30"


def new_user(client, email):
    """Sign up and return the headers that log this user in."""
    details = {"name": "Test", "email": email, "password": "correct-horse"}
    token = client.post("/api/v1/auth/signup", json=details).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def asha(client):
    return new_user(client, "asha@example.com")


@pytest.fixture
def ravi(client):
    return new_user(client, "ravi@example.com")


def create(client, headers, **changes):
    body = {"company": "Acme", "role": "Developer"} | changes
    return client.post(URL, json=body, headers=headers)


def patch(client, headers, application_id, **changes):
    return client.patch(f"{URL}/{application_id}", json=changes, headers=headers)


def add_interview(client, headers, application_id, **changes):
    body = {"scheduled_at": WHEN} | changes
    return client.post(f"{URL}/{application_id}/interviews", json=body, headers=headers)


def listed(client, headers):
    return client.get(URL, headers=headers).json()


def test_create_list_update_and_delete(client, asha):
    created = create(client, asha, notes="Referral")
    assert created.status_code == 201
    assert created.json()["stage"] == "WISHLIST"

    application_id = created.json()["id"]
    updated = patch(client, asha, application_id, role="Lead").json()
    # Fields that were not sent keep their values.
    assert (updated["role"], updated["company"], updated["notes"]) == ("Lead", "Acme", "Referral")
    assert listed(client, asha) == [updated]

    assert client.delete(f"{URL}/{application_id}", headers=asha).status_code == 204
    assert listed(client, asha) == []


def test_add_update_and_delete_an_interview(client, db, asha):
    application_id = create(client, asha).json()["id"]
    added = add_interview(client, asha, application_id, round="Technical")
    assert added.status_code == 201
    url = f"{URL}/{application_id}/interviews/{added.json()['id']}"

    updated = client.patch(url, json={"notes": "Bring laptop"}, headers=asha).json()
    assert (updated["round"], updated["notes"]) == ("Technical", "Bring laptop")
    assert listed(client, asha)[0]["interviews"] == [updated]

    assert client.delete(url, headers=asha).status_code == 204
    assert listed(client, asha)[0]["interviews"] == []
    assert db.scalar(select(Interview)) is None


def test_deleting_an_application_deletes_its_interviews(client, db, asha):
    application_id = create(client, asha).json()["id"]
    add_interview(client, asha, application_id)
    client.delete(f"{URL}/{application_id}", headers=asha)
    assert db.scalar(select(Interview)) is None


def test_an_application_can_move_between_any_stages(client, asha):
    application_id = create(client, asha).json()["id"]
    for stage in ("OFFER", "WISHLIST", "REJECTED", "APPLIED", "INTERVIEW", "WISHLIST"):
        assert patch(client, asha, application_id, stage=stage).json()["stage"] == stage
    assert patch(client, asha, application_id, stage="MAYBE").status_code == 422


def test_entering_applied_fills_an_empty_date(client, asha):
    today = date.today().isoformat()
    assert create(client, asha, stage="APPLIED").json()["applied_date"] == today

    application_id = create(client, asha).json()["id"]
    assert patch(client, asha, application_id, stage="APPLIED").json()["applied_date"] == today


def test_other_stages_leave_the_date_empty(client, asha):
    application_id = create(client, asha).json()["id"]
    assert patch(client, asha, application_id, stage="INTERVIEW").json()["applied_date"] is None


def test_an_existing_applied_date_is_never_overwritten(client, asha):
    old = "2026-03-01"
    assert create(client, asha, stage="APPLIED", applied_date=old).json()["applied_date"] == old

    application_id = create(client, asha, applied_date=old).json()["id"]
    assert patch(client, asha, application_id, stage="APPLIED").json()["applied_date"] == old
    patch(client, asha, application_id, stage="REJECTED")
    assert patch(client, asha, application_id, stage="APPLIED").json()["applied_date"] == old


def test_a_cleared_date_stays_empty_while_already_applied(client, asha):
    application_id = create(client, asha, stage="APPLIED").json()["id"]
    cleared = patch(client, asha, application_id, stage="APPLIED", applied_date=None)
    assert cleared.json()["applied_date"] is None


@pytest.mark.parametrize("field", ["company", "role"])
@pytest.mark.parametrize("value", ["", "   ", None])
def test_company_and_role_cannot_be_blank(client, asha, field, value):
    assert create(client, asha, **{field: value}).status_code == 422
    application_id = create(client, asha).json()["id"]
    assert patch(client, asha, application_id, **{field: value}).status_code == 422


@pytest.mark.parametrize("job_url", ["acme.com/jobs", "ftp://acme.com", "javascript:alert(1)"])
def test_job_url_must_be_a_web_link(client, asha, job_url):
    assert create(client, asha, job_url=job_url).status_code == 422
    application_id = create(client, asha).json()["id"]
    assert patch(client, asha, application_id, job_url=job_url).status_code == 422


def test_job_url_may_be_empty_or_http(client, asha):
    assert create(client, asha, job_url="").json()["job_url"] is None
    for job_url in ("http://acme.com", "https://acme.com/jobs/1"):
        assert create(client, asha, job_url=job_url).json()["job_url"] == job_url


def test_interview_time_is_stored_in_utc_and_returned_marked(client, db, asha):
    application_id = create(client, asha).json()["id"]
    added = add_interview(client, asha, application_id).json()

    assert db.scalar(select(Interview)).scheduled_at == datetime(2027, 1, 5, 10, 0)
    assert added["scheduled_at"] == "2027-01-05T10:00:00Z"
    assert listed(client, asha)[0]["interviews"][0]["scheduled_at"] == "2027-01-05T10:00:00Z"

    url = f"{URL}/{application_id}/interviews/{added['id']}"
    moved = client.patch(url, json={"scheduled_at": "2027-01-06T09:00:00-05:00"}, headers=asha)
    assert moved.json()["scheduled_at"] == "2027-01-06T14:00:00Z"


def test_interview_time_needs_a_timezone(client, asha):
    application_id = create(client, asha).json()["id"]
    naive = add_interview(client, asha, application_id, scheduled_at="2027-01-05T10:00:00")
    assert naive.status_code == 422


def test_every_endpoint_needs_a_login(client):
    calls = [
        ("GET", URL),
        ("POST", URL),
        ("PATCH", f"{URL}/1"),
        ("DELETE", f"{URL}/1"),
        ("POST", f"{URL}/1/interviews"),
        ("PATCH", f"{URL}/1/interviews/1"),
        ("DELETE", f"{URL}/1/interviews/1"),
    ]
    for method, url in calls:
        assert client.request(method, url, json={}).status_code == 401, (method, url)


def test_a_user_cannot_see_change_or_delete_another_users_data(client, db, asha, ravi):
    application_id = create(client, asha).json()["id"]
    interview_id = add_interview(client, asha, application_id).json()["id"]
    before = listed(client, asha)
    application_url = f"{URL}/{application_id}"
    interview_url = f"{application_url}/interviews/{interview_id}"

    assert listed(client, ravi) == []
    assert patch(client, ravi, application_id, company="Mine").status_code == 404
    assert client.delete(application_url, headers=ravi).status_code == 404
    assert add_interview(client, ravi, application_id).status_code == 404
    assert client.patch(interview_url, json={"round": "x"}, headers=ravi).status_code == 404
    assert client.delete(interview_url, headers=ravi).status_code == 404

    assert listed(client, asha) == before
    assert len(db.scalars(select(Application)).all()) == 1


def test_an_interview_cannot_be_reached_through_another_application(client, asha, ravi):
    ashas = create(client, asha).json()["id"]
    interview_id = add_interview(client, asha, ashas).json()["id"]
    ravis = create(client, ravi).json()["id"]
    second = create(client, asha).json()["id"]

    # Neither someone else's application, nor a different one of your own.
    for headers, application_id in ((ravi, ravis), (asha, second)):
        url = f"{URL}/{application_id}/interviews/{interview_id}"
        assert client.patch(url, json={"round": "x"}, headers=headers).status_code == 404
        assert client.delete(url, headers=headers).status_code == 404
