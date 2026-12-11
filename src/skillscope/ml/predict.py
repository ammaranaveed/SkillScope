"""Load saved models and turn raw user input into ranked predictions."""

from __future__ import annotations

import json
import re
import warnings
from functools import lru_cache
from pathlib import Path
from typing import Iterable

import joblib
import pandas as pd
import sklearn
from sklearn.pipeline import Pipeline

from skillscope.config import MODELS_DIR
from skillscope.etl.clean import SKILL_SEPARATOR
from skillscope.etl.skills import canonical_skill
from skillscope.ml.tracks import TRACKS


def _require_track(track: str) -> None:
    if track not in TRACKS:
        raise ValueError(f"Unknown track {track!r}. Choose from {sorted(TRACKS)}")


def normalize_skills(skills: str | Iterable[str] | None) -> str:
    """Clean user-typed skills into the training format 'python|sql|power bi'.

    Accepts a list, or text separated by commas, semicolons, '|' or new lines.
    Lowercases, trims spaces, maps alias spellings ('powerbi' -> 'power bi') and
    removes duplicates (keeping the order).
    """
    if skills is None:
        return ""
    parts = re.split(r"[,;|\n]", skills) if isinstance(skills, str) else list(skills)

    seen: set[str] = set()
    cleaned: list[str] = []
    for part in parts:
        skill = canonical_skill(str(part).strip().lower())
        if skill and skill not in seen:
            seen.add(skill)
            cleaned.append(skill)
    return SKILL_SEPARATOR.join(cleaned)


@lru_cache(maxsize=8)
def load_model(track: str, models_dir: Path = MODELS_DIR) -> Pipeline:
    """Load a saved Pipeline from disk (cached, so it is read only once)."""
    _require_track(track)
    models_dir = Path(models_dir)
    path = models_dir / f"{track}.joblib"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Train it first: "
            f"python scripts/final_evaluate.py --track {track}"
        )

    info = load_info(track, models_dir)
    built_with = info.get("sklearn_version")
    if built_with and built_with != sklearn.__version__:
        warnings.warn(
            f"{track} was saved with scikit-learn {built_with}, "
            f"but {sklearn.__version__} is installed. Results may differ."
        )
    return joblib.load(path)


def load_info(track: str, models_dir: Path = MODELS_DIR) -> dict:
    """Read the model's info file (metrics, training date, versions). {} if missing."""
    _require_track(track)
    path = Path(models_dir) / f"{track}_info.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def known_skills(pipeline: Pipeline) -> set[str]:
    """The skills the model saw during training (anything else is ignored by it)."""
    vectorizer = pipeline.named_steps["features"].named_transformers_["skills"]
    return set(vectorizer.vocabulary_)


def build_input_frame(
    job_title: str, skills_text: str, schedule: str | None, remote: bool
) -> pd.DataFrame:
    """One-row table with the raw columns the Pipeline expects."""
    return pd.DataFrame(
        [
            {
                "job_title": job_title,
                "skills": skills_text,
                "job_schedule_type": schedule,
                "job_work_from_home": bool(remote),
            }
        ]
    )


def rank_labels(pipeline: Pipeline, frame: pd.DataFrame, top_k: int = 3) -> list[dict]:
    """Return the top_k labels with their decision scores (best first).

    A score is a margin, NOT a probability: use it to compare labels with each
    other, not as 'percent confident'.
    """
    scores = pipeline.decision_function(frame)[0]
    classes = pipeline.classes_
    best_first = scores.argsort()[::-1][:top_k]
    return [
        {"label": str(classes[i]), "score": round(float(scores[i]), 3)}
        for i in best_first
    ]


def predict_job(
    track: str,
    job_title: str,
    skills: str | Iterable[str] | None,
    schedule: str | None = None,
    remote: bool = False,
    top_k: int = 3,
    models_dir: Path = MODELS_DIR,
) -> dict:
    """Predict from raw user input with a saved model.

    Returns the ranked predictions plus which skills the model recognised.
    Raises ValueError when the input is not enough for the chosen track.
    """
    _require_track(track)
    title = (job_title or "").strip()
    if track == "title_skills" and not title:
        raise ValueError("The title_skills model needs a job title.")

    pipeline = load_model(track, models_dir)

    skills_text = normalize_skills(skills)
    listed = skills_text.split(SKILL_SEPARATOR) if skills_text else []
    vocabulary = known_skills(pipeline)
    used = [s for s in listed if s in vocabulary]
    unrecognised = [s for s in listed if s not in vocabulary]

    if track == "skills_only" and not used:
        raise ValueError("The skills_only model needs at least one recognised skill.")

    frame = build_input_frame(title, skills_text, schedule, remote)
    return {
        "track": track,
        "predictions": rank_labels(pipeline, frame, top_k),
        "skills_used": used,
        "unrecognised_skills": unrecognised,
    }