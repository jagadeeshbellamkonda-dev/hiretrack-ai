import pytest
from sqlalchemy import select

from app import ai
from app.core.config import get_settings
from app.models import Application, Match
from app.services.match_service import score_skills

URL = "/api/v1/matches"
RESUME = "Python developer. Built SQL reports for 40 users and saved 10,000 rupees."


def skill(name, required=True, in_resume=True, evidence=""):
    return ai.Skill(name=name, required=required, in_resume=in_resume, evidence=evidence)


@pytest.fixture
def model_says(monkeypatch):
    """Make the AI return exactly these skills and bullets."""

    def set_answer(skills=None, bullets=("one", "two", "three")):
        if skills is None:
            skills = [skill("Python", evidence="Python developer")]
        answer = ai.Analysis(skills=skills, bullets=list(bullets))
        monkeypatch.setattr(ai, "analyze", lambda resume, job: answer)

    return set_answer


def save_resume(client, headers, content=RESUME):
    client.post("/api/v1/resumes", json={"content": content}, headers=headers)


def match(client, headers, job="We need Python."):
    return client.post(URL, json={"job_description": job}, headers=headers)


def save_as_application(client, headers, match_id, company="Acme", role="Developer"):
    body = {"company": company, "role": role}
    return client.post(f"{URL}/{match_id}/application", json=body, headers=headers)


# The scoring rules


def test_evidence_must_really_be_in_the_resume_ignoring_case_and_spaces():
    resume = "Built   REST\nAPIs in Python"
    assert score_skills([skill("API", evidence="built rest apis")], resume) == (100, [])
    for bad in (
        skill("API", evidence="built GraphQL APIs"),
        skill("API", evidence="   "),
        skill("API", in_resume=False, evidence="Python"),
    ):
        assert score_skills([bad], resume) == (0, ["API"])


def test_required_skills_weigh_twice_as_much():
    found = {"evidence": "Python"}
    skills = [skill("Python", **found), skill("Docker", required=False)]
    assert score_skills(skills, "Python") == (67, ["Docker"])
    skills = [skill("Python", required=False, **found), skill("Docker")]
    assert score_skills(skills, "Python") == (33, ["Docker"])


def test_duplicate_skills_are_counted_once():
    skills = [
        skill("Docker", required=False, in_resume=False),
        skill(" docker ", in_resume=False),
        skill("Python", evidence="Python"),
    ]
    assert score_skills(skills, "Python") == (50, ["Docker"])


# Creating and reading a match


def test_create_and_read_a_match_with_the_fake(client, db, asha):
    save_resume(client, asha)
    created = match(client, asha)
    assert created.status_code == 201
    body = created.json()
    # Python and SQL are found (2 each), out of a total weight of 8.
    assert body["fit_score"] == 50
    assert body["missing_skills"] == ["FastAPI", "Docker", "Communication"]
    assert len(body["bullets"]) == 3
    assert body["provider"] == "fake"
    assert db.scalar(select(Match)).fit_score == 50

    read = client.get(f"{URL}/{body['id']}", headers=asha).json()
    assert read == body | {"provider": None}


def test_a_bullet_with_a_new_number_gets_a_warning(client, asha, model_says):
    save_resume(client, asha)
    model_says(bullets=["Served 40 users", "Saved 10000 rupees", "Cut costs by 25%"])
    created = match(client, asha).json()
    warnings = [bullet["warning"] for bullet in created["bullets"]]
    assert warnings[:2] == [None, None]
    assert "25" in warnings[2]

    # A newer resume with that number does not change the old match's warning.
    save_resume(client, asha, "Cut costs by 25%")
    read = client.get(f"{URL}/{created['id']}", headers=asha).json()
    assert read["bullets"] == created["bullets"]


@pytest.mark.parametrize(
    "answer",
    [
        {"skills": []},
        {"skills": [skill("  ")]},
        {"bullets": ["one", "two"]},
        {"bullets": ["one", "two", "three", "four"]},
        {"bullets": ["one", "two", " "]},
    ],
)
def test_an_incomplete_answer_is_refused_and_not_saved(client, db, asha, model_says, answer):
    save_resume(client, asha)
    model_says(**answer)
    response = match(client, asha)
    assert response.status_code == 502
    assert "incomplete" in response.json()["detail"]
    assert db.scalar(select(Match)) is None


def test_a_match_needs_a_resume(client, asha):
    response = match(client, asha)
    assert response.status_code == 409
    assert "resume" in response.json()["detail"]


def test_job_description_rules(client, asha):
    save_resume(client, asha)
    assert match(client, asha, "  \n ").status_code == 422
    assert match(client, asha, "x" * 15_000).status_code == 201
    too_long = match(client, asha, "x" * 15_001)
    assert too_long.status_code == 422
    assert "15,000" in too_long.json()["detail"]


def test_ai_failures_reach_the_user_as_a_message(client, asha, monkeypatch):
    save_resume(client, asha)
    monkeypatch.setattr(get_settings(), "ai_provider", "claude")  # The key is blank in tests.
    response = match(client, asha)
    assert response.status_code == 503
    assert "ANTHROPIC_API_KEY" in response.json()["detail"]


# Saving a match as an application


def test_save_a_match_to_the_wishlist_only_once(client, db, asha):
    save_resume(client, asha)
    match_id = match(client, asha).json()["id"]

    saved = save_as_application(client, asha, match_id)
    assert saved.status_code == 201
    assert saved.json()["stage"] == "WISHLIST"
    assert db.scalar(select(Application)).match_id == match_id
    assert client.get(f"{URL}/{match_id}", headers=asha).json()["application_id"] == 1

    assert save_as_application(client, asha, match_id).status_code == 409
    assert len(db.scalars(select(Application)).all()) == 1


def test_deleting_the_application_frees_the_match(client, asha):
    save_resume(client, asha)
    match_id = match(client, asha).json()["id"]
    application_id = save_as_application(client, asha, match_id).json()["id"]
    client.delete(f"/api/v1/applications/{application_id}", headers=asha)
    assert save_as_application(client, asha, match_id).status_code == 201


def test_saving_needs_a_company_and_role(client, asha):
    save_resume(client, asha)
    match_id = match(client, asha).json()["id"]
    assert save_as_application(client, asha, match_id, company=" ").status_code == 422
    assert save_as_application(client, asha, match_id, role="").status_code == 422


def test_matches_are_private(client, db, asha, ravi):
    save_resume(client, asha)
    save_resume(client, ravi)
    match_id = match(client, asha).json()["id"]

    assert client.get(f"{URL}/{match_id}", headers=ravi).status_code == 404
    assert save_as_application(client, ravi, match_id).status_code == 404
    assert db.scalar(select(Application)) is None

    assert client.get(f"{URL}/{match_id}").status_code == 401
    assert match(client, {}).status_code == 401
    assert save_as_application(client, {}, match_id).status_code == 401
