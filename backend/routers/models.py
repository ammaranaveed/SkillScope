"""GET /api/models"""

from fastapi import APIRouter

from backend.deps import SettingsDep
from backend.services import models_registry

router = APIRouter(prefix="/api", tags=["models"])


@router.get("/models")
def models(settings: SettingsDep) -> dict:
    """The active models with their settings, metrics and training dates."""
    return models_registry.list_models(settings)