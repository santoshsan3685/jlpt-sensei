from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import CurriculumItem, Question, Unit
from app.schemas.learn import GrammarPoint, Level, UnitDetail, UnitSummary

_question_count = (
    select(func.count())
    .where(Question.unit == Unit.unit, Question.is_mock.is_(False))
    .correlate(Unit)
    .scalar_subquery()
)


def list_units(session: Session, level: Level | None = None) -> list[UnitSummary]:
    query = select(Unit.unit, Unit.level, Unit.title_en, _question_count.label("question_count"))
    if level:
        query = query.where(Unit.level == level)
    rows = session.execute(query.order_by(Unit.unit)).mappings()
    return [UnitSummary.model_validate(dict(r)) for r in rows]


def get_unit(session: Session, number: int) -> UnitDetail | None:
    row = session.execute(select(Unit, _question_count).where(Unit.unit == number)).one_or_none()
    if row is None:
        return None
    unit, question_count = row
    grammar = session.scalars(
        select(CurriculumItem)
        .where(CurriculumItem.unit == number, CurriculumItem.type == "grammar")
        .order_by(CurriculumItem.unit_position)
    )
    return UnitDetail(
        unit=unit.unit,
        level=unit.level,
        title_en=unit.title_en,
        note=unit.note,
        question_count=question_count,
        grammar=[GrammarPoint.model_validate(g) for g in grammar],
    )
