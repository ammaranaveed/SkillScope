"""Tests for the SQLite layer (a temporary database file)."""

from skillscope.db.database import (
    connect,
    count_jobs,
    finish_sync_run,
    last_successful_sync,
    save_jobs,
    start_sync_run,
)

T1 = "2026-12-06T10:00:00+00:00"
T2 = "2026-12-06T11:00:00+00:00"


def _job(slug="a", source="arbeitnow"):
    return {
        "source": source, "source_job_id": slug, "title": "Data Analyst",
        "company": "Acme", "location": "Berlin", "remote": False, "job_types": "",
        "tags": "", "posted_at": None, "url": f"https://example.com/{slug}",
        "description": "text", "skills": "python", "n_skills": 1, "fetched_at": T1,
    }


def test_new_jobs_are_inserted(tmp_path):
    with connect(tmp_path / "t.db") as conn:
        result = save_jobs(conn, [_job("a"), _job("b")], T1)
        assert result == {"inserted": 2, "already_known": 0}
        assert count_jobs(conn) == 2


def test_the_same_job_is_not_stored_twice(tmp_path):
    with connect(tmp_path / "t.db") as conn:
        save_jobs(conn, [_job("a"), _job("b")], T1)
        result = save_jobs(conn, [_job("a"), _job("b")], T2)
        assert result == {"inserted": 0, "already_known": 2}
        assert count_jobs(conn) == 2
        row = conn.execute("SELECT first_seen_at, last_seen_at FROM jobs WHERE source_job_id='a'").fetchone()
        assert row["first_seen_at"] == T1
        assert row["last_seen_at"] == T2


def test_same_id_from_different_sources_is_kept(tmp_path):
    # Job identity depends on both source and source job ID.
    with connect(tmp_path / "t.db") as conn:
        save_jobs(conn, [_job("a", "arbeitnow"), _job("a", "remotive")], T1)
        assert count_jobs(conn) == 2
        assert count_jobs(conn, "remotive") == 1


def test_sync_run_history(tmp_path):
    with connect(tmp_path / "t.db") as conn:
        assert last_successful_sync(conn, "arbeitnow") is None

        failed = start_sync_run(conn, "arbeitnow", T1)
        finish_sync_run(conn, failed, T1, "failed", error="network down")
        assert last_successful_sync(conn, "arbeitnow") is None  # a failure does not count

        ok = start_sync_run(conn, "arbeitnow", T2)
        finish_sync_run(conn, ok, T2, "success", fetched=10, inserted=8, already_known=2)
        assert last_successful_sync(conn, "arbeitnow") == T2
