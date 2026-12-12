"""GET /api/sync/status (read-only: syncing itself runs from the command line)"""

from fastapi import APIRouter

from backend.deps import SettingsDep
from backend.services import sync_status as sync_status_service

router = APIRouter(prefix="/api", tags=["pipeline"])


@router.get("/sync/status")
def sync_status(settings: SettingsDep) -> dict:
    """Per-source last sync, job counts and the most recent sync runs."""
    return sync_status_service.sync_status(settings)