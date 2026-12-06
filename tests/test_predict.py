"""Tests for loading saved models and predicting from raw user input."""

import joblib
import pandas as pd
import pytest

from skillscope.ml.pipeline import build_pipeline
from skillscope.ml.predict import normalize_skills, predict_job


def _toy_training_data():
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
    labels = pd.Series(
        ["Data Scientist", "Data Analyst", "Data Engineer", "Senior Data Engineer"] * 10
    )
    return frame, labels


@pytest.fixture
def models_dir(tmp_path):
    """A temporary folder holding a small trained 'skills_only' model."""
    X, y = _toy_training_data()
    pipe = build_pipeline("skills_meta").fit(X, y)
    joblib.dump(pipe, tmp_path / "skills_only.joblib")
    return tmp_path


def test_normalize_skills_from_text_and_list():
    assert normalize_skills("Python, SQL; python\nPower BI") == "python|sql|power bi"
    assert normalize_skills(["Python", " sql "]) == "python|sql"
    assert normalize_skills(None) == ""


def test_prediction_is_ranked_and_correct_on_an_obvious_case(models_dir):
    result = predict_job("skills_only", "", "spark, aws, kafka", models_dir=models_dir)
    assert len(result["predictions"]) == 3
    assert result["predictions"][0]["label"] == "Data Engineer"
    scores = [p["score"] for p in result["predictions"]]
    assert scores == sorted(scores, reverse=True)


def test_unrecognised_skills_are_reported(models_dir):
    result = predict_job("skills_only", "", "spark, aws, cobol", models_dir=models_dir)
    assert result["skills_used"] == ["spark", "aws"]
    assert result["unrecognised_skills"] == ["cobol"]


def test_skills_only_needs_a_recognised_skill(models_dir):
    with pytest.raises(ValueError):
        predict_job("skills_only", "", "cobol", models_dir=models_dir)


def test_skills_only_ignores_the_job_title(models_dir):
    # No-leakage check: changing the title must not change a skills-only prediction.
    a = predict_job("skills_only", "Data Scientist", "spark, aws, kafka", models_dir=models_dir)
    b = predict_job("skills_only", "Senior Data Engineer", "spark, aws, kafka", models_dir=models_dir)
    assert a["predictions"] == b["predictions"]


def test_title_skills_needs_a_title(tmp_path):
    with pytest.raises(ValueError):
        predict_job("title_skills", "  ", "sql", models_dir=tmp_path)


def test_missing_model_file_gives_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        predict_job("title_skills", "Data Analyst", "sql", models_dir=tmp_path)


def test_unknown_track_is_rejected():
    with pytest.raises(ValueError):
        predict_job("nonsense", "x", "sql")