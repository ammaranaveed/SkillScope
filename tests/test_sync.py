"""Tests for the shared sync workflow (temporary database, fake fetch)."""

import pytest

from skillscope.db.database import connect, count_jobs
from skillscope.ingestion.http import FetchError
from skillscope.ingestion.sync import is_too_soon, sync_source

T = "2026-12-06T10:00:00+00:00"


def _now():
    return T


def _normalize(raw, extractor, fetched_at):
    if raw.get("bad"):
        return None
    return {
        "source": "arbeitnow", "source_job_id": raw["id"], "title": "Data Analyst",
        "company": "Acme", "location": "Berlin", "remote": False, "job_types": "",
        "tags": "", "posted_at": None, "url": f"https://example.com/{raw['id']}",
        "description": "text", "skills": "python", "n_skills": 1, "fetched_at": fetched_at,
    }


def test_sync_stores_jobs_and_logs_the_run(tmp_path):
    raw = [{"id": "a"}, {"id": "b"}, {"id": "a"}, {"bad": True}]
    with connect(tmp_path / "t.db") as conn:
        result = sync_source(conn, "arbeitnow", lambda: raw, _normalize, None, now=_now)
        assert (result.fetched, result.invalid, result.inserted, result.already_known) == (4, 1, 2, 0)
        assert len(result.jobs) == 2
        assert count_jobs(conn) == 2
        row = conn.execute("SELECT status, fetched, inserted, invalid FROM sync_runs").fetchone()
        assert (row["status"], row["fetched"], row["inserted"], row["invalid"]) == ("success", 4, 2, 1)


def test_syncing_the_same_data_again_adds_nothing(tmp_path):
    raw = [{"id": "a"}, {"id": "b"}]
    with connect(tmp_path / "t.db") as conn:
        sync_source(conn, "arbeitnow", lambda: raw, _normalize, None, now=_now)
        second = sync_source(conn, "arbeitnow", lambda: raw, _normalize, None, now=_now)
        assert (second.inserted, second.already_known) == (0, 2)
        assert count_jobs(conn) == 2


def test_failed_fetch_is_logged_and_stores_nothing(tmp_path):
    def broken_fetch():
        raise FetchError("network down")

    with connect(tmp_path / "t.db") as conn:
        with pytest.raises(FetchError):
            sync_source(conn, "arbeitnow", broken_fetch, _normalize, None, now=_now)
        assert count_jobs(conn) == 0
        row = conn.execute("SELECT status, error FROM sync_runs").fetchone()
        assert row["status"] == "failed"
        assert "network down" in row["error"]


def test_minimum_gap_between_syncs():
    assert is_too_soon(None, T, 6) is False
    assert is_too_soon("2026-12-06T08:00:00+00:00", T, 6) is True    # 2 hours ago
    assert is_too_soon("2026-12-06T03:00:00+00:00", T, 6) is False   # 7 hours ago