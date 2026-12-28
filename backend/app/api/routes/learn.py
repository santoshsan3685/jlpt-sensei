from typing import Annotated

from fastapi import APIRouter, HTTPException, Path

from app.db.session import SessionDep
from app.schemas.learn import Level, UnitDetail, UnitSummary
from app.services import learn

router = APIRouter(prefix="/units", tags=["learn"])


@router.get("")
def list_units(session: SessionDep, level: Level | None = None) -> list[UnitSummary]:
    return learn.list_units(session, level)


@router.get("/{unit}")
def get_unit(session: SessionDep, unit: Annotated[int, Path(ge=1, le=50)]) -> UnitDetail:
    if (found := learn.get_unit(session, unit)) is None:
        raise HTTPException(404, "Unit not found")
    return found
