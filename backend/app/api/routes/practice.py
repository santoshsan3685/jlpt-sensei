from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request

from app.api.deps import DeviceId, limit_attempts
from app.db.session import SessionDep
from app.schemas.practice import AttemptIn, AttemptOut, PracticeQuestion, UnitProgress
from app.services import practice

router = APIRouter(tags=["practice"])


@router.get("/practice/questions")
def practice_questions(
    session: SessionDep,
    unit: Annotated[int, Query(ge=1, le=50)],
    limit: Annotated[int, Query(ge=1, le=20)] = 10,
) -> list[PracticeQuestion]:
    return practice.pick_questions(session, unit, limit)


@router.post("/attempts", status_code=201)
def create_attempt(
    request: Request, session: SessionDep, device_id: DeviceId, attempt: AttemptIn
) -> AttemptOut:
    limit_attempts(request)
    if practice.storage_full(session):
        raise HTTPException(503, "Answers can't be saved right now.")
    is_correct = practice.record_attempt(session, device_id, attempt)
    if is_correct is None:
        raise HTTPException(404, "Question not found")
    return AttemptOut(is_correct=is_correct)


@router.get("/progress/units")
def progress_by_unit(session: SessionDep, device_id: DeviceId) -> list[UnitProgress]:
    return practice.unit_progress(session, device_id)
