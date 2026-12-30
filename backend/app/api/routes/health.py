from fastapi import APIRouter

from app import __version__
from app.schemas.health import HealthOut

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> HealthOut:
    """Liveness only. It does not query the database, so a DB outage can't trigger restarts."""
    return HealthOut(version=__version__)
