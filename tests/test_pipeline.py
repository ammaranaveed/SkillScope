"""Tests for the pipeline, classifier factory, tracks and metrics (tiny toy data)."""

import joblib
import pandas as pd
import pytest

from skillscope.ml.evaluate import compute_metrics
from skillscope.ml.labels import to_family
from skillscope.ml.pipeline import (
    ALL_FEATURE_SETS,
    add_model_columns,
    build_pipeline,
    make_classifier,
    split_skills,
)
from skillscope.ml.tracks import make_labels


def _toy():
    """40 postings, 4 easily separable categories, with all columns the pipeline may use."""
    frame = pd.DataFrame(
        {
            "skills": ["python|sql|pandas", "python|sql|tableau",
                       "spark|aws|kafka", "spark|aws|airflow"] * 10,
            "job_title": ["Data Scientist", "Data Analyst",
                          "Data Engineer", "Senior Data Engineer"] * 10,
            "job_schedule_type": ["Full-time", "Contractor", None, "Full-time"] * 10,
            "job_work_from_home": [False, True, False, True] * 10,
        }
    )
    labels = ["Data Scientist", "Data Analyst", "Data Engineer", "Senior Data Engineer"] * 10
    return frame, pd.Series(labels)


def test_split_skills_basic():
    assert split_skills("python|sql|power bi") == ["python", "sql", "power bi"]


def test_split_skills_empty():
    assert split_skills("") == []


def test_unknown_feature_set_raises():
    with pytest.raises(ValueError):
        build_pipeline("nonsense")


@pytest.mark.parametrize("feature_set", ALL_FEATURE_SETS)
def test_pipeline_learns_toy_data(feature_set):
    X, y = _toy()
    pipe = build_pipeline(feature_set)
    pipe.fit(X, y)
    predictions = pipe.predict(X)
    assert len(predictions) == len(y)
    assert (predictions == y).mean() >= 0.9


def test_pipeline_survives_joblib_round_trip(tmp_path):
    # The checklist item "saved model reloads (joblib)" in miniature,
    # using the biggest pipeline (title + skills + numeric + categorical).
    X, y = _toy()
    pipe = build_pipeline("full").fit(X, y)
    path = tmp_path / "model.joblib"
    joblib.dump(pipe, path)

    reloaded = joblib.load(path)
    assert list(reloaded.predict(X)) == list(pipe.predict(X))


def test_to_family_strips_senior():
    labels = pd.Series(["Senior Data Engineer", "Data Analyst", "Machine Learning Engineer"])
    assert to_family(labels).tolist() == [
        "Data Engineer", "Data Analyst", "Machine Learning Engineer"
    ]


def test_metrics_perfect_prediction():
    metrics = compute_metrics(["a", "b", "a", "b"], ["a", "b", "a", "b"])
    assert metrics["accuracy"] == 1.0
    assert metrics["macro_f1"] == 1.0


def test_metrics_majority_prediction():
    # Always answering "a": accuracy 0.5, but macro-F1 only (0.667 + 0) / 2.
    metrics = compute_metrics(["a", "a", "b", "b"], ["a", "a", "a", "a"])
    assert metrics["accuracy"] == pytest.approx(0.5)
    assert metrics["macro_f1"] == pytest.approx(1 / 3, abs=0.01)


def test_add_model_columns():
    df = pd.DataFrame(
        {
            "skills": ["python|sql", ""],
            "job_title": ["a", "b"],
            "job_schedule_type": [None, "Full-time"],
            "job_work_from_home": [True, False],
        }
    )
    out = add_model_columns(df)
    assert out["n_skills"].tolist() == [2, 0]
    assert out["remote"].tolist() == [1, 0]
    assert out["schedule"].tolist() == ["unknown", "Full-time"]
    assert "n_skills" not in df.columns  # the input table must not be modified


def test_make_classifier_applies_params():
    clf = make_classifier("LinearSVC", {"C": 0.5, "class_weight": "balanced"})
    assert clf.C == 0.5
    assert clf.class_weight == "balanced"


def test_make_classifier_unknown_name():
    with pytest.raises(ValueError):
        make_classifier("MagicForest")


def test_make_labels_modes():
    labels = pd.Series(["Senior Data Analyst", "Cloud Engineer"])
    assert make_labels(labels, "classes").tolist() == ["Senior Data Analyst", "Cloud Engineer"]
    assert make_labels(labels, "families").tolist() == ["Data Analyst", "Cloud Engineer"]


def test_make_labels_unknown_mode():
    with pytest.raises(ValueError):
        make_labels(pd.Series(["x"]), "nonsense")