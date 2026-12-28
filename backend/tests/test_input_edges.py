"""Regression tests for bad or repeated input that reached the database."""

import uuid

import pytest

from app.api import deps
from app.db.models import Attempt, Unit
from app.services import practice as practice_service
from app.services.rate_limit import SlidingWindow
from tests.test_schema import question


@pytest.fixture
def practice(session, client):
    session.add(Unit(unit=1, level="N5", title_en="Test unit"))
    session.flush()
    session.add(question("Q1"))
    session.flush()
    return client


@pytest.mark.parametrize("unit", [0, 51, 2147483648])
def test_out_of_range_unit_is_rejected(client, unit):
    assert client.get(f"/units/{unit}").status_code == 422


@pytest.mark.parametrize("question_id", ["", "Q\x00", "Q 1", "Q" * 65])
def test_malformed_question_id_is_rejected(client, question_id):
    body = {"id": str(uuid.uuid4()), "question_id": question_id, "selected_index": 0}
    res = client.post("/attempts", json=body, headers={"X-Device-Id": str(uuid.uuid4())})
    assert res.status_code == 422


def test_resend_with_another_answer_keeps_the_first_result(practice, session):
    headers = {"X-Device-Id": str(uuid.uuid4())}
    body = {"id": str(uuid.uuid4()), "question_id": "Q1", "selected_index": 1}
    first = practice.post("/attempts", json=body, headers=headers)
    second = practice.post("/attempts", json=body | {"selected_index": 0}, headers=headers)
    assert (first.json(), second.json()) == ({"is_correct": False}, {"is_correct": False})
    assert session.get(Attempt, uuid.UUID(body["id"])).selected_index == 1


def test_oversized_body_is_rejected(client):
    res = client.post(
        "/attempts", content=b" " * 20_000, headers={"Content-Type": "application/json"}
    )
    assert res.status_code == 413


def test_invalid_requests_do_not_use_up_the_shared_limit(practice, monkeypatch):
    monkeypatch.setattr(deps, "attempt_window", SlidingWindow(per_client=1, overall=1))
    headers = {"X-Device-Id": str(uuid.uuid4())}
    for _ in range(3):
        assert practice.post("/attempts", json={}, headers=headers).status_code == 422
    body = {"id": str(uuid.uuid4()), "question_id": "Q1", "selected_index": 0}
    assert practice.post("/attempts", json=body, headers=headers).status_code == 201


def test_answers_are_refused_when_storage_is_full(practice, session, monkeypatch):
    monkeypatch.setattr(practice_service, "MAX_LEARNER_BYTES", 0)
    body = {"id": str(uuid.uuid4()), "question_id": "Q1", "selected_index": 0}
    res = practice.post("/attempts", json=body, headers={"X-Device-Id": str(uuid.uuid4())})
    assert res.status_code == 503
    assert session.get(Attempt, uuid.UUID(body["id"])) is None
