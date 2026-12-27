"""Tests for the cleaning step using small synthetic datasets.

Covers skill normalisation, missing skills, duplicate detection,
missing labels, output columns and CSV round-trip consistency.
No full historical dataset is required.
"""

import pandas as pd

from skillscope.etl.clean import clean_jobs, load_clean_jobs


def _row(**overrides):
    """One valid raw row; tests change only the fields they care about."""
    base = {
        "job_title_short": "Data Analyst",
        "job_title": "Data Analyst",
        "job_location": "Lahore, Pakistan",
        "job_country": "Pakistan",
        "job_schedule_type": "Full-time",
        "job_work_from_home": False,
        "job_posted_date": pd.Timestamp("2023-05-01 10:00:00"),
        "company_name": "Acme",
        "job_via": "via LinkedIn",
        "job_skills": "['Python', 'sql', 'python']",
    }
    base.update(overrides)
    return base


def test_skills_are_normalised_and_joined():
    clean = clean_jobs(pd.DataFrame([_row()]))
    assert clean.loc[0, "skills"] == "python|sql"
    assert clean.loc[0, "n_skills"] == 2
    assert bool(clean.loc[0, "has_skills"]) is True


def test_rows_without_skills_are_flagged():
    clean = clean_jobs(pd.DataFrame([_row(job_skills=None)]))
    assert clean.loc[0, "skills"] == ""
    assert clean.loc[0, "n_skills"] == 0
    assert bool(clean.loc[0, "has_skills"]) is False


def test_duplicate_postings_are_removed():
    # Same posting seen on two job boards: only the job_via differs.
    raw = pd.DataFrame([_row(), _row(job_via="via Indeed")])
    assert len(clean_jobs(raw)) == 1


def test_different_company_is_not_a_duplicate():
    raw = pd.DataFrame([_row(), _row(company_name="Other Ltd")])
    assert len(clean_jobs(raw)) == 2


def test_rows_without_label_are_dropped():
    raw = pd.DataFrame([_row(), _row(job_title_short=None, company_name="X")])
    assert len(clean_jobs(raw)) == 1


def test_output_columns():
    clean = clean_jobs(pd.DataFrame([_row()]))
    for column in ("skills", "n_skills", "has_skills", "posted_month"):
        assert column in clean.columns
    assert "job_skills" not in clean.columns
    assert clean.loc[0, "posted_month"] == "2023-05"


def test_clean_csv_round_trip(tmp_path):
    raw = pd.DataFrame([_row(job_skills=None), _row(job_title="Other", job_skills="['sql']")])
    clean = clean_jobs(raw)
    path = tmp_path / "clean.csv"
    clean.to_csv(path, index=False)

    loaded = load_clean_jobs(path)
    assert loaded["skills"].tolist() == ["", "sql"]
    assert loaded["has_skills"].tolist() == [False, True]
    assert pd.api.types.is_datetime64_any_dtype(loaded["job_posted_date"])
