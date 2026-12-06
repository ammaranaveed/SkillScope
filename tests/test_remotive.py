"""Tests for the Remotive ingestion (mocked data, no internet)."""

import pytest

from skillscope.config import REMOTIVE_URL
from skillscope.etl.skill_extractor import SkillExtractor
from skillscope.ingestion.http import FetchError
from skillscope.ingestion.remotive import fetch_raw_jobs, normalize_job

NOW = "2026-12-06T10:00:00+00:00"
EXTRACTOR = SkillExtractor({"python", "sql", "tableau", "r"})


def _raw(**overrides):
    base = {
        "id": 4242,
        "url": "https://remotive.com/remote-jobs/data/data-analyst-4242",
        "title": "Data Analyst",
        "company_name": "Acme",
        "category": "Data",
        "job_type": "full_time",
        "publication_date": "2026-12-05T10:23:26",
        "candidate_required_location": "Worldwide",
        "salary": "$40,000 - $50,000",
        "description": "<p>We use <b>Python</b> and SQL &amp; Tableau.</p>",
    }
    base.update(overrides)
    return base


def test_normalize_valid_job():
    job = normalize_job(_raw(), EXTRACTOR, NOW)
    assert job["source"] == "remotive"
    assert job["source_job_id"] == "4242"
    assert job["title"] == "Data Analyst"
    assert job["remote"] is True
    assert job["location"] == "Worldwide"
    assert job["job_types"] == "full_time"
    assert job["tags"] == "Data"
    assert job["posted_at"] == "2026-12-05T10:23:26+00:00"
    assert job["description"] == "We use Python and SQL & Tableau."
    assert job["skills"] == "python|sql|tableau"
    assert job["url"].startswith("https://remotive.com/")


def test_unusable_records_are_rejected():
    for broken in ({"id": None}, {"url": ""}, {"title": ""}):
        assert normalize_job(_raw(**broken), EXTRACTOR, NOW) is None


def test_bad_date_and_missing_description_are_handled():
    job = normalize_job(_raw(publication_date="not a date", description=None), EXTRACTOR, NOW)
    assert job["posted_at"] is None
    assert job["skills"] == ""


def test_fetch_returns_the_jobs_list_with_a_single_request():
    calls = []

    def fake_get(url, params=None, session=None):
        calls.append(url)
        return {"job-count": 2, "jobs": [{"id": 1}, {"id": 2}]}

    assert len(fetch_raw_jobs(get=fake_get)) == 2
    assert calls == [REMOTIVE_URL]


def test_fetch_rejects_an_unexpected_response_shape():
    def fake_get(url, params=None, session=None):
        return {"oops": 1}

    with pytest.raises(FetchError):
        fetch_raw_jobs(get=fake_get)