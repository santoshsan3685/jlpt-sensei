from typing import Literal

from pydantic import BaseModel, ConfigDict

Level = Literal["N5", "N4"]


class UnitSummary(BaseModel):
    unit: int
    level: Level
    title_en: str
    question_count: int


class GrammarPoint(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    written: str
    meaning_en: str
    example_ja: str | None
    example_en: str | None


class UnitDetail(UnitSummary):
    note: str | None
    grammar: list[GrammarPoint]
