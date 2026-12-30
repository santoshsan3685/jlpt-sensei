"""Read and validate the open content files. Nothing here touches the database."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

Level = Literal["N5", "N4", "N3", "N2", "N1"]
Text = Annotated[str, Field(min_length=1)]


class ContentError(Exception):
    """The content files are inconsistent. The message lists every problem found."""


class GrammarIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: Text
    pattern: Text
    meaning_en: Text
    example_ja: Text
    example_en: Text


class UnitIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    unit: int = Field(ge=1, le=50)
    level: Literal["N5", "N4"]
    title_en: Text
    note: str | None = None
    grammar: list[GrammarIn]


class CurriculumIn(BaseModel):
    # Extra keys are ignored on purpose: textbook_lesson and source_type stay out of the database.
    model_config = ConfigDict(extra="ignore")
    id: Text
    type: Literal["vocab", "grammar", "phrase"]
    written: Text
    kana: str = ""
    romaji: str = ""
    meaning_en: str
    jlpt_level: Literal["", "N5", "N4", "N3", "N2", "N1"]
    level_estimated: Literal["", "N5", "N4", "N3", "N2", "N1", "N1+"] = ""
    category: str = ""
    example_ja: str = ""
    example_en: str = ""
    grammar_note: str = ""
    public_ok: Literal["Y"]


class ExampleIn(BaseModel):
    ja: Text
    en: Text


class QuestionIn(BaseModel):
    """Mirrors .claude/skills/jlpt-question-writer/schema.json, with id and unit required."""

    model_config = ConfigDict(extra="forbid")
    id: Text
    level: Literal["N5", "N4"]
    unit: int = Field(ge=1, le=50)
    item_id: str | None = None
    is_mock: bool = False
    section: Literal["vocabulary", "kanji", "grammar", "reading"]
    format: Text
    passage: str | None = None
    stem: Text
    reading_kana: str | None = None
    options: list[Text] = Field(min_length=4, max_length=4)
    answer_index: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=10)
    extra_example: ExampleIn | None = None
    grammar_point: str | None = None
    vocab_target: str | None = None
    tags: list[str] = []
    source: str | None = None


@dataclass
class Content:
    """Rows ready to upsert, keyed like the database columns."""

    units: list[dict[str, Any]]
    items: list[dict[str, Any]]
    questions: list[dict[str, Any]]


def _read(path: Path, model: type[BaseModel]) -> list[Any]:
    return TypeAdapter(list[model]).validate_python(json.loads(path.read_text(encoding="utf-8")))


def _curriculum_row(c: CurriculumIn) -> dict[str, Any]:
    level = c.jlpt_level or c.level_estimated.rstrip("+")
    return {
        "id": c.id,
        "type": c.type,
        "level": level or None,
        "level_estimated": bool(level and not c.jlpt_level),
        "category": c.category or None,
        "written": c.written,
        "kana": c.kana or None,
        "romaji": c.romaji or None,
        "meaning_en": c.meaning_en,
        "example_ja": c.example_ja or None,
        "example_en": c.example_en or None,
        "note": c.grammar_note or None,
        "unit": None,
        "unit_position": None,
    }


def _grammar_row(g: GrammarIn, unit: UnitIn, position: int) -> dict[str, Any]:
    return {
        "type": "grammar",
        "level": unit.level,  # the unit decides, so N5 learners can find every N5-unit point
        "level_estimated": False,
        "written": g.pattern,
        "meaning_en": g.meaning_en,
        "example_ja": g.example_ja,
        "example_en": g.example_en,
        "unit": unit.unit,
        "unit_position": position,
    }


def _duplicates(ids: list[Any]) -> list[Any]:
    return sorted({i for i in ids if ids.count(i) > 1}) if len(set(ids)) != len(ids) else []


def load_content(data_dir: Path) -> Content:
    units = _read(data_dir / "units/units.json", UnitIn)
    curriculum = _read(data_dir / "curriculum/public_subset.json", CurriculumIn)
    questions: list[QuestionIn] = []
    for path in sorted((data_dir / "questions").glob("*.questions.json")):
        questions += _read(path, QuestionIn)

    errors: list[str] = []
    if not questions:
        # Questions missing from the files are retired, so a wrong folder must not retire them all.
        errors.append(f"no questions found in {data_dir / 'questions'}")
    for label, ids in (
        ("unit", [u.unit for u in units]),
        ("curriculum id", [c.id for c in curriculum]),
        ("grammar item_id", [g.item_id for u in units for g in u.grammar]),
        ("question id", [q.id for q in questions]),
    ):
        errors += [f"duplicate {label}: {d}" for d in _duplicates(ids)]

    # units.json wins over the master list for the grammar points that appear in both.
    items = {c.id: _curriculum_row(c) for c in curriculum}
    blank = dict.fromkeys(("category", "kana", "romaji", "note"))
    for u in units:
        for position, g in enumerate(u.grammar, start=1):
            base = items.get(g.item_id, {"id": g.item_id, **blank})
            items[g.item_id] = base | _grammar_row(g, u, position)

    unit_levels = {u.unit: u.level for u in units}
    for q in questions:
        if q.unit not in unit_levels:
            errors.append(f"{q.id}: unknown unit {q.unit}")
        elif q.level != unit_levels[q.unit]:
            errors.append(f"{q.id}: level {q.level} but unit {q.unit} is {unit_levels[q.unit]}")
        if q.item_id is not None and q.item_id not in items:
            errors.append(f"{q.id}: unknown item_id {q.item_id}")
    if errors:
        raise ContentError("\n".join(errors))

    return Content(
        units=[u.model_dump(include={"unit", "level", "title_en", "note"}) for u in units],
        items=list(items.values()),
        questions=[
            q.model_dump(exclude={"grammar_point", "vocab_target", "tags"}) for q in questions
        ],
    )
