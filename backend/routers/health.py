"""GET /api/health"""

import sqlite3
from pathlib import Path

from fastapi import APIRouter

from backend import __version__
from backend.deps import SettingsDep
from backend.schemas import HealthResponse
from skillscope.db.database import connect, count_jobs
from skillscope.ml.tracks import TRACKS

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(settings: SettingsDep) -> HealthResponse:
    """Is the API alive, can it read the database, and are both model files present?"""
    models = {track: (Path(settings.models_dir) / f"{track}.joblib").exists() for track in TRACKS}
    database, jobs = "ok", None
    try:
        with connect(settings.db_path) as conn:
            jobs = count_jobs(conn)
    except (sqlite3.Error, OSError):
        database = "error"
    status = "ok" if database == "ok" and all(models.values()) else "degraded"
    return HealthResponse(
        status=status, database=database, jobs=jobs, models=models, version=__version__
    )