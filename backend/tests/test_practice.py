import uuid
from pathlib import Path

import pytest
from fastapi import HTTPException, Request
from sqlalchemy import func, select

from app.api import deps
from app.db.models import Attempt, CurriculumItem, Unit, UserItemStat
from app.services import practice, rate_limit
from app.services.rate_limit import SlidingWindow
from tests.test_schema import question

DEVICE, OTHER_DEVICE = str(uuid.uuid4()), str(uuid.uuid4())
OPTIONS = ["が", "を", "で", "へ"]


@pytest.fixture(autouse=True)
def fresh_window(monkeypatch):
    """The real window is module-level state, so each test gets its own."""
    monkeypatch.setattr(deps, "attempt_window", SlidingWindow(per_client=60, overall=600))


@pytest.fixture(autouse=True)
def seeded(session):
    session.add_all([Unit(unit=n, level="N5", title_en=f"Unit {n}") for n in (1, 2, 3)])
    session.flush()
    session.add(CurriculumItem(id="G1", type="grammar", written="〜が", meaning_en="subject"))
    session.flush()
    session.add_all(
        [
            question("Q1", item_id="G1", answer_index=2, options=OPTIONS),
            question("Q2", item_id="G1"),
            question("Q3"),
            question("Q4", unit=2),
            question("Q-mock", item_id="G1", is_mock=True),
        ]
    )
    session.flush()


def answer(client, question_id="Q1", selected=2, device=DEVICE, id=None):
    return client.post(
        "/attempts",
        json={
            "id": id or str(uuid.uuid4()),
            "question_id": question_id,
            "selected_index": selected,
        },
        headers={"X-Device-Id": device},
    )


def count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def stats(session) -> dict[tuple[str, str], tuple[int, int]]:
    columns = (UserItemStat.device_id, UserItemStat.item_id)
    rows = session.execute(select(*columns, UserItemStat.correct, UserItemStat.wrong))
    return {(str(device), item): (correct, wrong) for device, item, correct, wrong in rows}


# GET /practice/questions


@pytest.mark.parametrize(
    ("unit", "expected"), [(1, {"Q1", "Q2", "Q3"}), (2, {"Q4"}), (3, set()), (50, set())]
)
def test_questions_come_from_the_unit_and_are_never_mock(client, unit, expected):
    response = client.get("/practice/questions", params={"unit": unit, "limit": 20})
    assert response.status_code == 200
    ids = [q["id"] for q in response.json()]
    assert len(ids) == len(expected)
    assert set(ids) == expected


def test_shuffled_options_keep_their_stored_index(client, monkeypatch):
    monkeypatch.setattr(practice.random, "shuffle", lambda options: options.reverse())
    questions = client.get("/practice/questions", params={"unit": 1}).json()
    q1 = next(q for q in questions if q["id"] == "Q1")
    assert q1["options"] == [{"index": i, "text": OPTIONS[i]} for i in (3, 2, 1, 0)]
    assert q1["answer_index"] == 2


def test_question_limit_is_respected(client):
    response = client.get("/practice/questions", params={"unit": 1, "limit": 2})
    assert len(response.json()) == 2


@pytest.mark.parametrize(
    "params",
    [{}, {"unit": 0}, {"unit": 51}, {"unit": 1, "limit": 0}, {"unit": 1, "limit": 21}],
)
def test_bad_question_query_is_rejected(client, params):
    assert client.get("/practice/questions", params=params).status_code == 422


# POST /attempts


@pytest.mark.parametrize(("selected", "is_correct"), [(2, True), (0, False)])
def test_server_grades_and_stores_the_answer(client, session, selected, is_correct):
    response = answer(client, selected=selected)
    assert response.status_code == 201
    assert response.json() == {"is_correct": is_correct}
    stored = session.scalars(select(Attempt)).one()
    assert (str(stored.device_id), stored.question_id) == (DEVICE, "Q1")
    assert (stored.selected_index, stored.is_correct) == (selected, is_correct)


@pytest.mark.parametrize("question_id", ["Q-missing", "Q-mock"])
def test_unknown_or_mock_question_stores_nothing(client, session, question_id):
    assert answer(client, question_id).status_code == 404
    assert (count(session, Attempt), count(session, UserItemStat)) == (0, 0)


def test_resending_an_attempt_counts_once(client, session):
    id = str(uuid.uuid4())
    assert [answer(client, id=id).status_code for _ in range(2)] == [201, 201]
    assert count(session, Attempt) == 1
    assert stats(session) == {(DEVICE, "G1"): (1, 0)}


def test_stats_accumulate_per_device_and_item(client, session):
    answer(client, "Q1", 2)
    answer(client, "Q1", 0)
    answer(client, "Q2", 0)  # another question about the same item
    answer(client, "Q1", 1, device=OTHER_DEVICE)
    assert stats(session) == {(DEVICE, "G1"): (2, 1), (OTHER_DEVICE, "G1"): (0, 1)}


def test_question_without_an_item_writes_no_stats(client, session):
    assert answer(client, "Q3", 0).status_code == 201
    assert (count(session, Attempt), count(session, UserItemStat)) == (1, 0)


@pytest.mark.parametrize(
    "change",
    [
        {"id": "not-a-uuid"},
        {"question_id": ""},
        {"question_id": "Q" * 65},
        {"selected_index": -1},
        {"selected_index": 4},
        {"selected_index": None},
    ],
)
def test_invalid_attempt_is_rejected(client, session, change):
    body = {"id": str(uuid.uuid4()), "question_id": "Q1", "selected_index": 0} | change
    response = client.post("/attempts", json=body, headers={"X-Device-Id": DEVICE})
    assert response.status_code == 422
    assert count(session, Attempt) == 0


@pytest.mark.parametrize("headers", [{}, {"X-Device-Id": "not-a-uuid"}])
def test_device_id_must_be_a_uuid(client, session, headers):
    body = {"id": str(uuid.uuid4()), "question_id": "Q1", "selected_index": 0}
    assert client.post("/attempts", json=body, headers=headers).status_code == 422
    assert client.get("/progress/units", headers=headers).status_code == 422
    assert count(session, Attempt) == 0


# GET /progress/units


def test_progress_counts_distinct_questions_for_this_device(client):
    answer(client, "Q4", 1)
    answer(client, "Q1", 0)
    answer(client, "Q1", 2)
    answer(client, "Q1", 2)
    answer(client, "Q2", 3)
    answer(client, "Q3", 0, device=OTHER_DEVICE)

    def progress(device):
        return client.get("/progress/units", headers={"X-Device-Id": device}).json()

    assert progress(DEVICE) == [
        {"unit": 1, "attempted": 2, "correct": 1},
        {"unit": 2, "attempted": 1, "correct": 0},
    ]
    assert progress(OTHER_DEVICE) == [{"unit": 1, "attempted": 1, "correct": 1}]
    assert progress(str(uuid.uuid4())) == []


# Rate limit


@pytest.mark.parametrize("caps", [{"per_client": 1, "overall": 9}, {"per_client": 9, "overall": 1}])
def test_too_many_answers_get_429_and_are_not_stored(client, session, monkeypatch, caps):
    monkeypatch.setattr(deps, "attempt_window", SlidingWindow(**caps))
    assert [answer(client).status_code for _ in range(2)] == [201, 429]
    assert count(session, Attempt) == 1


def limited(headers: dict[str, str]) -> bool:
    """Would this caller be refused by the current window?"""
    scope = {
        "type": "http",
        "client": ("10.0.0.1", 1234),  # the host's proxy, the same for every caller
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
    }
    try:
        deps.limit_attempts(Request(scope))
    except HTTPException as error:
        assert error.status_code == 429
        return True
    return False


@pytest.mark.parametrize(
    ("first", "second", "refused"),
    [
        # A faked X-Forwarded-For doesn't make a caller look new.
        (
            {"CF-Connecting-IP": "203.0.113.9", "X-Forwarded-For": "6.6.6.6"},
            {"CF-Connecting-IP": "203.0.113.9", "X-Forwarded-For": "7.7.7.7"},
            True,
        ),
        ({"CF-Connecting-IP": "203.0.113.9"}, {"CF-Connecting-IP": "203.0.113.10"}, False),
        # One IPv6 connection gets a whole /64 of addresses, so it counts as one caller.
        ({"CF-Connecting-IP": "2001:db8:0:1::1"}, {"CF-Connecting-IP": "2001:db8:0:1::2"}, True),
        ({"CF-Connecting-IP": "2001:db8:0:1::1"}, {"CF-Connecting-IP": "2001:db8:0:2::1"}, False),
        # Without a usable Cloudflare address, everyone shares the proxy's limit.
        ({"X-Forwarded-For": "6.6.6.6"}, {"X-Forwarded-For": "7.7.7.7"}, True),
        ({"CF-Connecting-IP": "junk1"}, {"CF-Connecting-IP": "junk2"}, True),
    ],
)
def test_limit_uses_the_address_cloudflare_reports(monkeypatch, first, second, refused):
    monkeypatch.setattr(deps, "attempt_window", SlidingWindow(per_client=1, overall=9))
    assert not limited(first)
    assert limited(second) is refused


def test_answers_are_limited_per_address(client, session, monkeypatch):
    monkeypatch.setattr(deps, "attempt_window", SlidingWindow(per_client=1, overall=9))
    statuses = []
    for address in ("203.0.113.9", "203.0.113.9", "203.0.113.10"):
        client.headers["CF-Connecting-IP"] = address
        statuses.append(answer(client).status_code)
    assert statuses == [201, 429, 201]
    assert count(session, Attempt) == 2


def test_server_ignores_forwarded_addresses():
    """Uvicorn trusts them from some peers unless told not to, so the flag must be there."""
    dockerfile = Path(__file__).parents[1] / "Dockerfile"
    assert "--no-proxy-headers" in dockerfile.read_text()


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(rate_limit.time, "monotonic", lambda: now[0])
    return now


def test_window_caps_each_client_and_frees_up_gradually(clock):
    window = SlidingWindow(per_client=2, overall=10, seconds=60)
    assert window.allow("a")
    clock[0] += 30
    assert window.allow("a")
    assert not window.allow("a")
    assert window.allow("b")
    clock[0] += 29.9
    assert not window.allow("a")
    clock[0] += 0.1  # only the first call has expired; refused calls used no quota
    assert window.allow("a")
    assert not window.allow("a")


def test_window_caps_all_clients_together(clock):
    window = SlidingWindow(per_client=5, overall=2, seconds=60)
    assert [window.allow(c) for c in "abc"] == [True, True, False]
    clock[0] += 60
    assert window.allow("c")
    assert dict(window._counts) == {"c": 1}  # expired clients are forgotten
