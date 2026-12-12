"""Backend settings: read from environment variables, with safe local defaults.

PowerShell example:
    $env:SKILLSCOPE_CORS_ORIGINS = "http://localhost:5173,https://my-app.vercel.app"
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from skillscope.config import DB_PATH, MODELS_DIR, REPORTS_DIR

DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")


def _env_path(name: str, default: Path) -> Path:
    value = os.getenv(name, "").strip()
    return Path(value) if value else default


def _env_origins() -> tuple[str, ...]:
    raw = os.getenv("SKILLSCOPE_CORS_ORIGINS", "")
    origins = tuple(item.strip().rstrip("/") for item in raw.split(",") if item.strip())
    return origins or DEFAULT_CORS_ORIGINS


@dataclass(frozen=True)
class Settings:
    """Where the API finds its data. Tests pass their own values."""

    db_path: Path = field(default_factory=lambda: _env_path("SKILLSCOPE_DB_PATH", DB_PATH))
    models_dir: Path = field(default_factory=lambda: _env_path("SKILLSCOPE_MODELS_DIR", MODELS_DIR))
    reports_dir: Path = field(default_factory=lambda: _env_path("SKILLSCOPE_REPORTS_DIR", REPORTS_DIR))
    cors_origins: tuple[str, ...] = field(default_factory=_env_origins)