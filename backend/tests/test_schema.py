import uuid

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.db.models import Attempt, Base, Chunk, CurriculumItem, Question, Source, Unit


def question(id: str, **kw) -> Question:
    fields = {
        "unit": 1,
        "level": "N5",
        "section": "grammar",
        "format": "grammar_form",
        "stem": "ねこ（　）います。",
        "options": ["が", "を", "で", "へ"],
        "answer_index": 0,
        "explanation": "が marks what exists.",
    }
    return Question(id=id, **(fields | kw))


@pytest.fixture
def seeded(session):
    session.add(Unit(unit=1, level="N5", title_en="Test unit"))
    session.add(Source(id="s", title="Test"))
    session.flush()
    session.add(CurriculumItem(id="G1", type="grammar", written="〜が", meaning_en="subject"))
    session.add_all([question("Q1"), question("Q-mock", is_mock=True)])
    common = {"type": "word", "source_id": "s", "level": "N5", "title": "t", "text": "t"}
    for vis in ("public", "private"):
        session.add(Chunk(id=vis, visibility=vis, content_hash="h", tokens="", **common))
    session.flush()
    return session


def as_role(session, role: str, user_id: uuid.UUID | None = None) -> None:
    session.execute(
        text("SELECT set_config('request.jwt.claim.sub', :u, true)"), {"u": str(user_id or "")}
    )
    session.execute(text(f"SET LOCAL ROLE {role}"))


def ids(session, table: str) -> set[str]:
    return set(session.scalars(text(f"SELECT id::text FROM {table}")))


def test_migration_matches_models(engine):
    with engine.connect() as conn:
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []


def test_every_table_has_row_level_security(engine):
    with engine.connect() as conn:
        unprotected = conn.scalars(
            text(
                "SELECT relname FROM pg_class WHERE relkind = 'r' "
                "AND relnamespace = 'public'::regnamespace AND NOT relrowsecurity"
            )
        ).all()
    assert unprotected == []


def test_anon_cannot_see_mock_questions_or_private_chunks(seeded):
    as_role(seeded, "anon")
    assert ids(seeded, "questions") == {"Q1"}
    assert ids(seeded, "chunks") == {"public"}


@pytest.mark.parametrize("table", ["attempts", "user_item_stats", "tutor_logs", "alembic_version"])
def test_anon_cannot_read_learner_tables(seeded, table):
    as_role(seeded, "anon")
    with pytest.raises(ProgrammingError, match="permission denied"):
        seeded.execute(text(f"SELECT * FROM {table}"))


@pytest.mark.parametrize("role", ["anon", "authenticated"])
def test_public_roles_cannot_write(seeded, role):
    as_role(seeded, role)
    with pytest.raises(ProgrammingError, match="permission denied"):
        seeded.execute(text("UPDATE questions SET answer_index = 1"))


def test_users_see_only_their_own_attempts(seeded):
    me, other, mine = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    answer = {"question_id": "Q1", "selected_index": 0, "is_correct": True}
    seeded.add_all(
        [
            Attempt(id=mine, user_id=me, **answer),
            Attempt(id=uuid.uuid4(), user_id=other, **answer),
            Attempt(id=uuid.uuid4(), device_id=uuid.uuid4(), **answer),
        ]
    )
    seeded.flush()
    as_role(seeded, "authenticated", me)
    assert ids(seeded, "attempts") == {str(mine)}


@pytest.mark.parametrize("learner", [{}, {"user_id": uuid.uuid4(), "device_id": uuid.uuid4()}])
def test_attempt_needs_exactly_one_learner(seeded, learner):
    seeded.add(
        Attempt(id=uuid.uuid4(), question_id="Q1", selected_index=0, is_correct=True, **learner)
    )
    with pytest.raises(IntegrityError, match="ck_attempts_one_learner"):
        seeded.flush()
