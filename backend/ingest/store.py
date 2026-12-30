"""Write content to Postgres. Every write is an upsert by id, so re-running is safe."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import case, cast, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import ARRAY, TEXT, insert
from sqlalchemy.orm import Session

from app.db.models import Base, Chunk, CurriculumItem, Question, Source, Unit
from app.services.embeddings import Embedder
from ingest.chunks import SOURCES
from ingest.content import Content

ROWS_PER_STATEMENT = 500
CHUNKS_PER_REQUEST = 64  # short chunks: well under Voyage's 32K-token request limit


def _upsert(session: Session, model: type[Base], rows: list[dict[str, Any]], **extra: Any) -> None:
    key = model.__table__.primary_key.columns.keys()
    for start in range(0, len(rows), ROWS_PER_STATEMENT):
        stmt = insert(model).values(rows[start : start + ROWS_PER_STATEMENT])
        changes = {c: stmt.excluded[c] for c in rows[0] if c not in key}
        for column, build in extra.items():
            changes[column] = build(stmt.excluded)
        session.execute(stmt.on_conflict_do_update(index_elements=key, set_=changes))


@dataclass
class Removed:
    """Ids that went live earlier and that this run took away from learners."""

    questions: list[str]
    grammar: list[str]


def _remove_missing(session: Session, content: Content) -> Removed:
    """Stop showing content that left the files. Rows stay, because past answers refer to them."""
    questions = session.scalars(
        update(Question)
        .where(Question.id.not_in([q["id"] for q in content.questions]), ~Question.retired)
        .values(retired=True)
        .returning(Question.id)
    )
    grammar = session.scalars(
        update(CurriculumItem)
        .where(
            CurriculumItem.id.not_in([i["id"] for i in content.items]),
            CurriculumItem.unit.is_not(None),
        )
        .values(unit=None, unit_position=None)
        .returning(CurriculumItem.id)
    )
    return Removed(sorted(questions), sorted(grammar))


def store_content(session: Session, content: Content, chunks: list[dict[str, Any]]) -> Removed:
    """Make the database match the files, and report what learners will no longer see."""
    _upsert(session, Unit, content.units)
    _upsert(session, CurriculumItem, content.items)
    _upsert(session, Source, SOURCES)
    _upsert(session, Question, [q | {"retired": False} for q in content.questions])
    removed = _remove_missing(session, content)

    # array_to_tsvector stores Sudachi's tokens as they are; to_tsvector would re-parse them.
    rows = [c | {"tokens": func.array_to_tsvector(cast(c["tokens"], ARRAY(TEXT)))} for c in chunks]

    def keep_if_unchanged(column: Any) -> Callable[[Any], Any]:
        return lambda new: case((Chunk.content_hash == new.content_hash, column), else_=None)

    _upsert(
        session,
        Chunk,
        rows,
        embedding=keep_if_unchanged(Chunk.embedding),
        embedding_model=keep_if_unchanged(Chunk.embedding_model),
    )
    # Chunks are derived data: drop any that this content no longer produces, such as the chunk of
    # a question that has just been reserved for a mock test.
    session.execute(
        delete(Chunk).where(
            Chunk.source_id.in_([s["id"] for s in SOURCES]),
            Chunk.id.not_in([c["id"] for c in chunks]),
        )
    )
    session.commit()
    return removed


def embed_missing(session: Session, embedder: Embedder) -> tuple[int, int]:
    """Embed new or changed chunks. Commits per batch, so an interrupted run can resume."""
    count = tokens = 0
    stale = or_(Chunk.embedding.is_(None), Chunk.embedding_model != embedder.model)
    query = select(Chunk.id, Chunk.text).where(stale).order_by(Chunk.id)
    pending = session.execute(query).all()
    for start in range(0, len(pending), CHUNKS_PER_REQUEST):
        batch = pending[start : start + CHUNKS_PER_REQUEST]
        result = embedder.embed_documents([row.text for row in batch])
        for row, vector in zip(batch, result.vectors, strict=True):
            session.execute(
                update(Chunk)
                .where(Chunk.id == row.id)
                .values(embedding=vector, embedding_model=embedder.model)
            )
        session.commit()
        count += len(batch)
        tokens += result.tokens
    return count, tokens
