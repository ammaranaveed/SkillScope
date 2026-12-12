"""Fixtures for the API tests: tiny models, small reports and a small database in a temp folder."""

from __future__ import annotations

import json

import joblib
import pandas as pd
import pytest
import sklearn
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.settings import Settings
from skillscope.db.database import connect, finish_sync_run, save_jobs, start_sync_run
from skillscope.ml.pipeline import build_pipeline

NOW = "2026-12-06T10:00:00+00:00"

HISTORICAL = {
    "schema_version": 1,
    "source": "Luke Barousse Data Jobs (Hugging Face), Apache-2.0",
    "period": {"start": "2023-01-01", "end": "2023-12-31"},
    "totals": {"rows": 100, "rows_with_skills": 85, "share_with_skills": 0.85, "remote_share": 0.09},
    "class_counts": [{"label": "Data Analyst", "count": 50, "share": 0.5}],
    "family_counts": [{"label": "Data Analyst", "count": 50, "share": 0.5}],
    "monthly_postings": [{"month": "2023-01", "count": 10}],
    "top_skills": [{"skill": "sql", "count": 60, "share": 0.7}],
    "top_pairs": [{"pair": ["python", "sql"], "count": 30, "share": 0.35}],
    "by_family": {
        "skills": ["sql"], "families": ["Data Analyst"],
        "family_sizes": {"Data Analyst": 50}, "share": {"Data Analyst": {"sql": 0.8}},
    },
    "monthly_skill_share": {"sql": [{"month": "2023-01", "share": 0.7}]},
}
DRIFT = {
    "rules_version": "v3", "reliable_families": ["Data Analyst"], "min_class_n": 30,
    "settings": {"A": {"description": "2023 test"}}, "data_drift": {},
}
VALIDATION = {
    "rules_version": "v3", "checked_rows": 10, "min_precision": 90.0,
    "precision": {"Data Analyst": 97.5}, "reliable": ["Data Analyst"], "unvalidated": [],
}


def _toy_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "skills": ["python|sql|pandas", "python|sql|tableau",
                       "spark|aws|kafka", "spark|aws|airflow"] * 10,
            "job_title": ["Data Scientist", "Data Analyst",
                          "Data Engineer", "Senior Data Engineer"] * 10,
            "job_schedule_type": ["Full-time", "Contractor", None, "Full-time"] * 10,
            "job_work_from_home": [False, True, False, True] * 10,
        }
    )


def _info(track: str, macro_f1: float) -> dict:
    return {
        "track": track, "classifier": "LinearSVC", "params": {"C": 0.1},
        "cv_macro_f1": 0.39,
        "test_metrics": {"accuracy": 0.5, "macro_f1": macro_f1, "weighted_f1": 0.5},
        "majority_baseline": {"accuracy": 0.3, "macro_f1": 0.05, "weighted_f1": 0.1},
        "train_rows": 40, "test_rows": 10,
        "train_period": ["2023-01-01", "2023-09-30"], "test_period": ["2023-10-01", "2023-12-31"],
        "trained_at_utc": NOW, "sklearn_version": sklearn.__version__,
        "pandas_version": pd.__version__,
    }


def _train_models(models_dir) -> None:
    models_dir.mkdir(parents=True)
    frame = _toy_frame()

    families = pd.Series(["Data Scientist", "Data Analyst", "Data Engineer", "Data Engineer"] * 10)
    joblib.dump(build_pipeline("skills_meta").fit(frame, families), models_dir / "skills_only.joblib")

    classes = pd.Series(
        ["Data Scientist", "Data Analyst", "Data Engineer", "Senior Data Engineer"] * 10
    )
    joblib.dump(build_pipeline("full").fit(frame, classes), models_dir / "title_skills.joblib")

    for track, f1 in (("skills_only", 0.4), ("title_skills", 0.9)):
        (models_dir / f"{track}_info.json").write_text(json.dumps(_info(track, f1)), encoding="utf-8")


def _job(source, job_id, title, skills, remote=False, posted_at=None, location="Berlin") -> dict:
    return {
        "source": source, "source_job_id": job_id, "title": title, "company": "Acme",
        "location": location, "remote": remote, "job_types": "", "tags": "",
        "posted_at": posted_at, "url": f"https://example.com/{job_id}", "description": "text",
        "skills": skills, "n_skills": len([s for s in skills.split("|") if s]),
    }


def _fill_database(db_path) -> None:
    jobs = [
        _job("arbeitnow", "a1", "Senior Data Engineer", "python|spark|aws",
             posted_at="2026-12-05T10:00:00+00:00"),
        _job("arbeitnow", "a2", "Sales Executive", "", posted_at=None),
        _job("arbeitnow", "a3", "Backend Software Engineer", "python|docker",
             posted_at="2026-12-04T10:00:00+00:00"),
        _job("remotive", "r1", "Data Analyst", "sql|excel", remote=True,
             posted_at="2026-12-06T09:00:00+00:00", location="Worldwide"),
    ]
    with connect(db_path) as conn:
        save_jobs(conn, jobs, NOW)
        ok = start_sync_run(conn, "arbeitnow", NOW)
        finish_sync_run(conn, ok, "2026-12-06T10:05:00+00:00", "success", fetched=3, inserted=3)
        bad = start_sync_run(conn, "remotive", NOW)
        finish_sync_run(conn, bad, "2026-12-06T10:06:00+00:00", "failed", error="HTTP 429")


@pytest.fixture(scope="module")
def api_settings(tmp_path_factory) -> Settings:
    base = tmp_path_factory.mktemp("api")
    models_dir, reports_dir, db_path = base / "models", base / "reports", base / "test.db"

    _train_models(models_dir)
    reports_dir.mkdir()
    for name, content in (
        ("historical_summary.json", HISTORICAL),
        ("drift_results.json", DRIFT),
        ("weak_label_validation.json", VALIDATION),
    ):
        (reports_dir / name).write_text(json.dumps(content), encoding="utf-8")
    _fill_database(db_path)

    return Settings(
        db_path=db_path, models_dir=models_dir, reports_dir=reports_dir,
        cors_origins=("http://localhost:5173",),
    )


@pytest.fixture(scope="module")
def client(api_settings) -> TestClient:
    return TestClient(create_app(api_settings))