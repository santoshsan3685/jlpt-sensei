"""Practice: reads stored questions and records answers. Never calls an LLM."""

import random
from uuid import UUID

from sqlalchemy import distinct, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Attempt, Question, UserItemStat
from app.schemas.practice import AttemptIn, Option, PracticeQuestion, UnitProgress

# The free database is 500 MB in total, so a flood of fake answers must not be able to fill it.
MAX_LEARNER_BYTES = 200 * 1024 * 1024


def _shuffled(options: list[str]) -> list[Option]:
    """Shuffle for display: in the stored data the first option is right far too often."""
    shuffled = [Option(index=i, text=text) for i, text in enumerate(options)]
    random.shuffle(shuffled)
    return shuffled


def pick_questions(session: Session, unit: int, limit: int) -> list[PracticeQuestion]:
    rows = session.scalars(
        select(Question)
        .where(Question.unit == unit, Question.in_practice())
        .order_by(func.random())
        .limit(limit)
    )
    fields = PracticeQuestion.model_fields.keys() - {"options"}
    return [
        PracticeQuestion(options=_shuffled(q.options), **{f: getattr(q, f) for f in fields})
        for q in rows
    ]


def storage_full(session: Session) -> bool:
    """True once anonymous answers fill their share of the database. Practice still works."""
    size = select(
        func.pg_total_relation_size("attempts") + func.pg_total_relation_size("user_item_stats")
    )
    return session.scalar(size) >= MAX_LEARNER_BYTES


def record_attempt(session: Session, device_id: UUID, attempt: AttemptIn) -> bool | None:
    """Grade and store one answer. Returns None if there is no such practice question."""
    question = session.scalar(
        select(Question).where(Question.id == attempt.question_id, Question.is_mock.is_(False))
    )
    # A question retired while someone was answering it is still accepted: they saw it.
    if question is None:
        return None
    is_correct = attempt.selected_index == question.answer_index

    inserted = session.scalar(
        insert(Attempt)
        .values(
            id=attempt.id,
            device_id=device_id,
            question_id=question.id,
            selected_index=attempt.selected_index,
            is_correct=is_correct,
        )
        .on_conflict_do_nothing(index_elements=["id"])
        .returning(Attempt.id)
    )
    if inserted is None:
        # A resend. The first answer stands, whatever this request says.
        return session.scalar(select(Attempt.is_correct).where(Attempt.id == attempt.id))
    if question.item_id:
        stats = insert(UserItemStat).values(
            device_id=device_id,
            item_id=question.item_id,
            correct=int(is_correct),
            wrong=int(not is_correct),
        )
        session.execute(
            stats.on_conflict_do_update(
                index_elements=["user_id", "device_id", "item_id"],
                set_={
                    "correct": UserItemStat.correct + stats.excluded.correct,
                    "wrong": UserItemStat.wrong + stats.excluded.wrong,
                    "updated_at": func.now(),
                },
            )
        )
    session.commit()
    return is_correct


def unit_progress(session: Session, device_id: UUID) -> list[UnitProgress]:
    rows = session.execute(
        select(
            Question.unit,
            func.count(distinct(Question.id)).label("attempted"),
            func.count(distinct(Question.id)).filter(Attempt.is_correct).label("correct"),
        )
        .join(Attempt, Attempt.question_id == Question.id)
        .where(Attempt.device_id == device_id, Question.in_practice())
        .group_by(Question.unit)
        .order_by(Question.unit)
    ).mappings()
    return [UnitProgress.model_validate(dict(r)) for r in rows]
