"""What learners see after content is taken out of the files and ingestion runs again."""

import uuid

import pytest
from sqlalchemy import text

from app.db.models import Attempt, Chunk, CurriculumItem, Question
from ingest.content import ContentError, load_content
from tests.test_ingest import QUESTION, UNIT, data_dir, ingest, write  # noqa: F401

HEADERS = {"X-Device-Id": str(uuid.uuid4())}
Q2 = QUESTION | {"id": "Q2"}


def answer(client, question_id: str) -> int:
    body = {"id": str(uuid.uuid4()), "question_id": question_id, "selected_index": 0}
    return client.post("/attempts", json=body, headers=HEADERS).status_code


@pytest.fixture
def removed(session, client, data_dir):  # noqa: F811
    """Q1 and Q2 were live and answered; then Q2 was deleted from the file."""
    ingest(session, data_dir)
    assert answer(client, "Q1") == answer(client, "Q2") == 201
    write(data_dir, "questions/a.questions.json", [QUESTION])
    ingest(session, data_dir)
    return client


def test_removed_question_is_no_longer_served_or_counted(removed):
    served = removed.get("/practice/questions", params={"unit": 1}).json()
    assert [q["id"] for q in served] == ["Q1"]
    assert removed.get("/units").json()[0]["question_count"] == 1
    assert removed.get("/units/1").json()["question_count"] == 1


def test_progress_never_exceeds_the_questions_left(removed):
    assert removed.get("/progress/units", headers=HEADERS).json() == [
        {"unit": 1, "attempted": 1, "correct": 1}
    ]


def test_past_answers_to_a_removed_question_are_kept(removed, session):
    assert session.query(Attempt).filter_by(question_id="Q2").count() == 1


def test_removed_question_is_hidden_from_the_public_rest_api(removed, session):
    session.execute(text("SET LOCAL ROLE anon"))
    assert session.scalars(text("SELECT id FROM questions")).all() == ["Q1"]


def test_restored_question_is_served_again(removed, session, data_dir):  # noqa: F811
    write(data_dir, "questions/a.questions.json", [QUESTION, Q2])
    ingest(session, data_dir)
    assert len(removed.get("/practice/questions", params={"unit": 1}).json()) == 2


def test_removed_grammar_point_leaves_its_unit_page(session, client, data_dir):  # noqa: F811
    ingest(session, data_dir)
    renamed = UNIT["grammar"][0] | {"item_id": "U01-NEW"}
    write(data_dir, "units/units.json", [UNIT | {"grammar": [renamed]}])
    write(data_dir, "curriculum/public_subset.json", [])
    write(data_dir, "questions/a.questions.json", [QUESTION | {"item_id": "U01-NEW"}])
    ingest(session, data_dir)
    assert [g["id"] for g in client.get("/units/1").json()["grammar"]] == ["U01-NEW"]
    assert session.get(CurriculumItem, "G1") is not None  # past stats may still point to it
    assert session.get(Chunk, "grammar:G1") is None


def test_missing_question_files_are_an_error_not_a_mass_removal(session, data_dir):  # noqa: F811
    ingest(session, data_dir)
    (data_dir / "questions/a.questions.json").unlink()
    with pytest.raises(ContentError, match="no questions found"):
        load_content(data_dir)
    assert session.query(Question).count() == 2
