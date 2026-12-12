"""GET /api/drift"""

from fastapi import APIRouter

from backend.deps import SettingsDep
from backend.services import drift as drift_service

router = APIRouter(prefix="/api", tags=["drift"])


@router.get("/drift")
def drift(settings: SettingsDep) -> dict:
    """Scores on 2023 vs live data and how often skills are listed now vs 2023."""
    return drift_service.drift_overview(settings)