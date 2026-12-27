"""SQLite storage for live job listings and the history of data syncs.

The jobs table stores listings identified by source and source_job_id.
The sync_runs table records synchronization status and processing counts.
Previously known listings retain their stored data while their
last_seen_at timestamp is refreshed.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from skillscope.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source        TEXT NOT NULL,
    source_job_id TEXT NOT NULL,
    title         TEXT NOT NULL,
    company       TEXT,
    location      TEXT,
    remote        INTEGER NOT NULL DEFAULT 0,
    job_types     TEXT,
    tags          TEXT,
    posted_at     TEXT,
    url           TEXT NOT NULL,
    description   TEXT,
    skills        TEXT NOT NULL DEFAULT '',
    n_skills      INTEGER NOT NULL DEFAULT 0,
    first_seen_at TEXT NOT NULL,
    last_seen_at  TEXT NOT NULL,
    UNIQUE (source, source_job_id)
);
CREATE INDEX IF NOT EXISTS idx_jobs_posted_at ON jobs (posted_at);
CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs (source);

CREATE TABLE IF NOT EXISTS sync_runs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source        TEXT NOT NULL,
    started_at    TEXT NOT NULL,
    finished_at   TEXT,
    status        TEXT NOT NULL,   -- running, success or failed
    fetched       INTEGER NOT NULL DEFAULT 0,
    inserted      INTEGER NOT NULL DEFAULT 0,
    already_known INTEGER NOT NULL DEFAULT 0,
    invalid       INTEGER NOT NULL DEFAULT 0,
    error         TEXT
);
"""

_INSERT_JOB = """
INSERT INTO jobs (source, source_job_id, title, company, location, remote, job_types,
                  tags, posted_at, url, description, skills, n_skills,
                  first_seen_at, last_seen_at)
VALUES (:source, :source_job_id, :title, :company, :location, :remote, :job_types,
        :tags, :posted_at, :url, :description, :skills, :n_skills, :now, :now)
"""


def utc_now() -> str:
    """Current time in UTC as text, e.g. '2026-12-06T10:15:00+00:00'."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect(path: Path = DB_PATH):
    """Open the database (creating the file and tables if needed) and close it afterwards."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        yield conn
    finally:
        conn.close()


def save_jobs(conn: sqlite3.Connection, jobs: list[dict], now: str) -> dict[str, int]:
    """Insert new jobs; jobs we already know only get a fresh 'last_seen_at'."""
    inserted = already_known = 0
    with conn:  # one transaction: all rows are saved together or not at all
        for job in jobs:
            existing = conn.execute(
                "SELECT id FROM jobs WHERE source = ? AND source_job_id = ?",
                (job["source"], job["source_job_id"]),
            ).fetchone()
            if existing:
                conn.execute("UPDATE jobs SET last_seen_at = ? WHERE id = ?", (now, existing["id"]))
                already_known += 1
            else:
                conn.execute(_INSERT_JOB, {**job, "remote": int(job["remote"]), "now": now})
                inserted += 1
    return {"inserted": inserted, "already_known": already_known}


def start_sync_run(conn: sqlite3.Connection, source: str, now: str) -> int:
    with conn:
        cursor = conn.execute(
            "INSERT INTO sync_runs (source, started_at, status) VALUES (?, ?, 'running')",
            (source, now),
        )
    return int(cursor.lastrowid)


def finish_sync_run(
    conn: sqlite3.Connection,
    run_id: int,
    now: str,
    status: str,
    fetched: int = 0,
    inserted: int = 0,
    already_known: int = 0,
    invalid: int = 0,
    error: str | None = None,
) -> None:
    with conn:
        conn.execute(
            "UPDATE sync_runs SET finished_at = ?, status = ?, fetched = ?, inserted = ?, "
            "already_known = ?, invalid = ?, error = ? WHERE id = ?",
            (now, status, fetched, inserted, already_known, invalid, error, run_id),
        )


def last_successful_sync(conn: sqlite3.Connection, source: str) -> str | None:
    row = conn.execute(
        "SELECT finished_at FROM sync_runs WHERE source = ? AND status = 'success' "
        "ORDER BY id DESC LIMIT 1",
        (source,),
    ).fetchone()
    return row["finished_at"] if row else None


def count_jobs(conn: sqlite3.Connection, source: str | None = None) -> int:
    if source:
        row = conn.execute("SELECT COUNT(*) AS n FROM jobs WHERE source = ?", (source,)).fetchone()
    else:
        row = conn.execute("SELECT COUNT(*) AS n FROM jobs").fetchone()
    return int(row["n"])
