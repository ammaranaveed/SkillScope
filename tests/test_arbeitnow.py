"""Tests for the Arbeitnow ingestion (mocked API data, no internet)."""

import pytest

from skillscope.etl.skill_extractor import SkillExtractor
from skillscope.ingestion.arbeitnow import SOURCE_NAME, fetch_raw_jobs, normalize_job
from skillscope.ingestion.http import FetchError

NOW = "2026-12-06T10:00:00+00:00"
EXTRACTOR = SkillExtractor({"python", "sql", "tableau", "r"})


def _raw(**overrides):
    base = {
        "slug": "data-analyst-berlin-123",
        "company_name": "Acme GmbH",
        "title": "Data Analyst (m/f/d)",
        "description": "&lt;p&gt;We use Python, SQL &amp;amp; Tableau.&lt;/p&gt;",
        "remote": True,
        "url": "https://www.arbeitnow.com/jobs/companies/acme/data-analyst-berlin-123",
        "tags": ["Data"],
        "job_types": [],
        "location": "Berlin",
        "created_at": 1_700_000_000,  # 2023-11-14 22:13:20 UTC
    }
    base.update(overrides)
    return base


def test_normalize_valid_job():
    job = normalize_job(_raw(), EXTRACTOR, NOW)
    assert job["source"] == SOURCE_NAME == "arbeitnow"
    assert job["source_job_id"] == "data-analyst-berlin-123"
    assert job["title"] == "Data Analyst (m/f/d)"
    assert job["company"] == "Acme GmbH"
    assert job["remote"] is True
    assert job["description"] == "We use Python, SQL & Tableau."
    assert job["skills"] == "python|sql|tableau"
    assert job["n_skills"] == 3
    assert job["posted_at"] == "2023-11-14T22:13:20+00:00"
    assert job["tags"] == "Data"
    assert job["url"].startswith("https://www.arbeitnow.com/")
    assert job["fetched_at"] == NOW


def test_unusable_records_are_rejected():
    for broken in ({"slug": ""}, {"url": ""}, {"title": ""}):
        assert normalize_job(_raw(**broken), EXTRACTOR, NOW) is None


def test_missing_date_and_description_are_handled():
    job = normalize_job(_raw(created_at=None, description=None), EXTRACTOR, NOW)
    assert job["posted_at"] is None
    assert job["skills"] == ""
    assert job["n_skills"] == 0


def test_fetch_follows_pages_until_there_is_no_next_link():
    pages = {
        1: {"data": [{"slug": "a"}], "links": {"next": "page2"}},
        2: {"data": [{"slug": "b"}], "links": {"next": None}},
    }

    def fake_get(url, params=None, session=None):
        return pages[params["page"]]

    jobs = fetch_raw_jobs(max_pages=5, get=fake_get, sleep=lambda s: None)
    assert [job["slug"] for job in jobs] == ["a", "b"]


def test_fetch_respects_the_page_limit_when_there_are_no_links():
    def fake_get(url, params=None, session=None):
        return {"data": [{"slug": f"job{params['page']}"}]}

    jobs = fetch_raw_jobs(max_pages=3, get=fake_get, sleep=lambda s: None)
    assert len(jobs) == 3


def test_fetch_stops_on_an_empty_page():
    calls = []

    def fake_get(url, params=None, session=None):
        calls.append(params["page"])
        return {"data": []}

    assert fetch_raw_jobs(max_pages=5, get=fake_get, sleep=lambda s: None) == []
    assert calls == [1]


def test_fetch_rejects_an_unexpected_response_shape():
    def fake_get(url, params=None, session=None):
        return {"oops": 1}

    with pytest.raises(FetchError):
        fetch_raw_jobs(get=fake_get, sleep=lambda s: None)