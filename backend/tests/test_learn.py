import pytest

from app.db.models import CurriculumItem, Unit
from tests.test_schema import question


@pytest.fixture(autouse=True)
def seeded(session):
    # Inserted out of order, so the ordering tests can fail.
    session.add_all(
        [
            Unit(unit=26, level="N4", title_en="Reasons"),
            Unit(unit=2, level="N5", title_en="Places"),
            Unit(unit=1, level="N5", title_en="Things", note="Start here"),
        ]
    )
    session.flush()
    for id, unit, position in [("G3", 1, 3), ("G1", 1, 1), ("G2", 1, 2), ("G9", 2, 1)]:
        session.add(
            CurriculumItem(
                id=id,
                type="grammar",
                written=f"〜{id}",
                meaning_en=f"meaning {id}",
                example_ja="いぬがいます。",
                unit=unit,
                unit_position=position,
            )
        )
    session.add_all([question("Q1"), question("Q2"), question("Q-mock", is_mock=True)])
    session.flush()


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, [(1, "N5", 2), (2, "N5", 0), (26, "N4", 0)]),
        ({"level": "N5"}, [(1, "N5", 2), (2, "N5", 0)]),
        ({"level": "N4"}, [(26, "N4", 0)]),
    ],
)
def test_units_are_ordered_and_do_not_count_mock_questions(client, params, expected):
    response = client.get("/units", params=params)
    assert response.status_code == 200
    assert [(u["unit"], u["level"], u["question_count"]) for u in response.json()] == expected


def test_unit_detail_lists_its_grammar_in_position_order(client):
    response = client.get("/units/1")
    assert response.status_code == 200
    body = response.json()
    assert [g["id"] for g in body["grammar"]] == ["G1", "G2", "G3"]
    assert body["grammar"][0] == {
        "id": "G1",
        "written": "〜G1",
        "meaning_en": "meaning G1",
        "example_ja": "いぬがいます。",
        "example_en": None,
    }
    assert (body["title_en"], body["note"], body["question_count"]) == ("Things", "Start here", 2)


def test_unit_without_grammar_has_an_empty_list(client):
    assert client.get("/units/26").json()["grammar"] == []


@pytest.mark.parametrize(
    ("path", "status"), [("/units?level=N3", 422), ("/units/abc", 422), ("/units/3", 404)]
)
def test_bad_or_missing_unit(client, path, status):
    assert client.get(path).status_code == status
