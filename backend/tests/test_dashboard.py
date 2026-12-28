import pytest

URL = "/api/v1/dashboard"
APPS = "/api/v1/applications"
WEEK = {"start": "2027-01-04T00:00:00+05:30", "end": "2027-01-11T00:00:00+05:30"}


def add(client, headers, stage="APPLIED", interviews=(), **fields):
    body = {"company": "Acme", "role": "Developer", "stage": stage} | fields
    application_id = client.post(APPS, json=body, headers=headers).json()["id"]
    for when in interviews:
        url = f"{APPS}/{application_id}/interviews"
        client.post(url, json={"scheduled_at": when, "round": "Technical"}, headers=headers)
    return application_id


def move(client, headers, application_id, stage):
    client.patch(f"{APPS}/{application_id}", json={"stage": stage}, headers=headers)


def dashboard(client, headers, week=WEEK):
    return client.get(URL, params=week, headers=headers)


def numbers(client, headers):
    body = dashboard(client, headers).json()
    return body["sent"], body["replies"], body["response_rate"]


def times(client, headers, week=WEEK):
    return [item["scheduled_at"] for item in dashboard(client, headers, week).json()["interviews"]]


def test_an_empty_account(client, asha):
    assert dashboard(client, asha).json() == {
        "stages": {"WISHLIST": 0, "APPLIED": 0, "INTERVIEW": 0, "OFFER": 0, "REJECTED": 0},
        "sent": 0,
        "replies": 0,
        "response_rate": None,
        "interviews": [],
    }


def test_stage_counts(client, asha):
    for stage in ("WISHLIST", "WISHLIST", "APPLIED", "OFFER"):
        add(client, asha, stage)
    assert dashboard(client, asha).json()["stages"] == {
        "WISHLIST": 2, "APPLIED": 1, "INTERVIEW": 0, "OFFER": 1, "REJECTED": 0,
    }


@pytest.mark.parametrize(
    "stage, expected",
    [
        ("WISHLIST", (0, 0, None)),
        ("APPLIED", (1, 0, 0)),
        ("INTERVIEW", (1, 1, 100)),
        ("OFFER", (1, 1, 100)),
    ],
)
def test_sent_and_reply_by_stage(client, asha, stage, expected):
    add(client, asha, stage)
    assert numbers(client, asha) == expected


def test_wishlist_moved_straight_to_rejected_was_never_sent(client, asha):
    move(client, asha, add(client, asha, "WISHLIST"), "REJECTED")
    assert numbers(client, asha) == (0, 0, None)


def test_rejected_counts_with_an_applied_date(client, asha):
    add(client, asha, "REJECTED", applied_date="2027-01-01")
    assert numbers(client, asha) == (1, 1, 100)


def test_rejected_counts_with_an_interview(client, asha):
    add(client, asha, "REJECTED", interviews=["2027-01-05T10:00:00Z"])
    assert numbers(client, asha) == (1, 1, 100)


def test_an_interview_is_a_reply_even_in_applied(client, asha):
    add(client, asha, "APPLIED", interviews=["2027-01-05T10:00:00Z"])
    assert numbers(client, asha) == (1, 1, 100)


def test_wishlist_never_counts_even_with_an_interview(client, asha):
    add(client, asha, "WISHLIST", interviews=["2027-01-05T10:00:00Z"])
    assert numbers(client, asha) == (0, 0, None)


def test_two_interviews_are_one_reply(client, asha):
    add(client, asha, "INTERVIEW", interviews=["2027-01-05T10:00:00Z", "2027-01-06T10:00:00Z"])
    add(client, asha, "APPLIED")
    assert numbers(client, asha) == (2, 1, 50)


@pytest.mark.parametrize("replies, sent, rate", [(1, 8, 13), (1, 3, 33), (2, 3, 67), (5, 8, 63)])
def test_the_rate_is_a_whole_number_with_halves_rounded_up(client, asha, replies, sent, rate):
    for number in range(sent):
        add(client, asha, "OFFER" if number < replies else "APPLIED")
    assert numbers(client, asha) == (sent, replies, rate)


def test_the_week_includes_its_start_and_excludes_its_end(client, asha):
    add(client, asha, interviews=[
        "2027-01-11T00:00:00+05:30",  # Next Monday: out.
        "2027-01-10T23:59:59+05:30",  # Last second: in.
        "2027-01-04T00:00:00+05:30",  # First moment: in.
        "2027-01-03T23:59:59+05:30",  # Last week: out.
    ])
    # In time order, although they were added the other way round.
    assert times(client, asha) == ["2027-01-03T18:30:00Z", "2027-01-10T18:29:59Z"]


def test_an_interview_comes_with_its_company_and_role(client, asha):
    add(client, asha, company="Globex", role="Analyst", interviews=["2027-01-05T10:00:00Z"])
    item = dashboard(client, asha).json()["interviews"][0]
    assert item == {
        "id": 1,
        "company": "Globex",
        "role": "Analyst",
        "round": "Technical",
        "scheduled_at": "2027-01-05T10:00:00Z",
    }


def test_the_week_the_clocks_go_forward_is_167_hours(client, asha):
    # London, March 2027. 168 hours would reach 01:00 on Monday.
    week = {"start": "2027-03-22T00:00:00+00:00", "end": "2027-03-29T00:00:00+01:00"}
    add(client, asha, interviews=["2027-03-28T23:30:00+01:00", "2027-03-29T00:30:00+01:00"])
    assert times(client, asha, week) == ["2027-03-28T22:30:00Z"]


def test_the_week_the_clocks_go_back_is_169_hours(client, asha):
    # London, October 2027. 168 hours would stop at 23:00 on Sunday.
    week = {"start": "2027-10-25T00:00:00+01:00", "end": "2027-11-01T00:00:00+00:00"}
    add(client, asha, interviews=["2027-10-31T23:30:00+00:00"])
    assert times(client, asha, week) == ["2027-10-31T23:30:00Z"]


@pytest.mark.parametrize(
    "start, end",
    [
        ("2027-01-04T00:00:00", "2027-01-11T00:00:00Z"),
        ("2027-01-04T00:00:00Z", "2027-01-11T00:00:00"),
        ("2027-01-04T00:00:00Z", "2027-01-04T00:00:00Z"),
        ("2027-01-11T00:00:00Z", "2027-01-04T00:00:00Z"),
        ("2027-01-04T00:00:00Z", "2027-01-12T00:00:01Z"),
    ],
    ids=["start has no timezone", "end has no timezone", "empty", "backwards", "too long"],
)
def test_bad_ranges_are_refused(client, asha, start, end):
    assert dashboard(client, asha, {"start": start, "end": end}).status_code == 422


def test_exactly_8_days_is_allowed_and_both_ends_are_needed(client, asha):
    week = {"start": "2027-01-04T00:00:00Z", "end": "2027-01-12T00:00:00Z"}
    assert dashboard(client, asha, week).status_code == 200
    assert dashboard(client, asha, {"start": week["start"]}).status_code == 422


def test_only_your_own_data_is_counted(client, asha, ravi):
    add(client, asha, "INTERVIEW", interviews=["2027-01-05T10:00:00Z"])
    body = dashboard(client, ravi).json()
    assert sum(body["stages"].values()) == 0
    assert (body["sent"], body["response_rate"], body["interviews"]) == (0, None, [])
    assert dashboard(client, {}).status_code == 401
