"""Information about the saved models, read from their *_info.json files."""

from __future__ import annotations

from pathlib import Path

from backend.settings import Settings
from skillscope.ml.predict import load_info
from skillscope.ml.tracks import TRACKS

INFO_KEYS = (
    "classifier", "params", "cv_macro_f1", "test_metrics", "majority_baseline",
    "train_rows", "test_rows", "train_period", "test_period",
    "trained_at_utc", "sklearn_version", "pandas_version",
)


def list_models(settings: Settings) -> dict:
    models = []
    for track, spec in TRACKS.items():
        info = load_info(track, settings.models_dir)
        path = Path(settings.models_dir) / f"{track}.joblib"
        available = path.exists()
        item = {
            "track": track,
            "description": spec.description,
            "feature_set": spec.feature_set,
            "label_mode": spec.label_mode,
            "available": available,
            "status": "active" if available else "missing",
            "file_size_kb": round(path.stat().st_size / 1024, 1) if available else None,
        }
        item.update({key: info.get(key) for key in INFO_KEYS})
        models.append(item)
    return {
        "models": models,
        "note": "Models are trained and replaced from the command line, not through this API.",
    }