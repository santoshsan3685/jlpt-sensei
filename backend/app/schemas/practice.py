from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.learn import Level


class Option(BaseModel):
    index: int  # position in the stored question; send this back as selected_index
    text: str


class Example(BaseModel):
    ja: str
    en: str


class PracticeQuestion(BaseModel):
    """Includes the answer on purpose: feedback must be instant, and the question bank is open."""

    id: str
    unit: int
    level: Level
    section: str
    format: str
    passage: str | None
    stem: str
    reading_kana: str | None
    options: list[Option]
    answer_index: int
    explanation: str
    extra_example: Example | None


class AttemptIn(BaseModel):
    id: UUID  # created by the client, so a retry is recorded once
    question_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    selected_index: int = Field(ge=0, le=3)


class AttemptOut(BaseModel):
    is_correct: bool


class UnitProgress(BaseModel):
    unit: int
    attempted: int  # distinct questions answered
    correct: int  # distinct questions answered correctly at least once
