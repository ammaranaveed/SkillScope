"""Named experiment 'tracks': which features and labels each model uses."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from skillscope.ml.labels import to_family


@dataclass(frozen=True)
class Track:
    name: str
    feature_set: str   # see ml/pipeline.py
    label_mode: str    # "classes" (10 labels) or "families" (7 labels)
    description: str


TRACKS = {
    "title_skills": Track(
        name="title_skills",
        feature_set="full",
        label_mode="classes",
        description="Title + skills + metadata -> 10 job categories",
    ),
    "skills_only": Track(
        name="skills_only",
        feature_set="skills_meta",
        label_mode="families",
        description="Skills + metadata, NO title -> 7 role families",
    ),
}


def make_labels(labels: pd.Series, label_mode: str) -> pd.Series:
    """Return the target column for a track."""
    if label_mode == "classes":
        return labels
    if label_mode == "families":
        return to_family(labels)
    raise ValueError(f"label_mode must be 'classes' or 'families', got {label_mode!r}")