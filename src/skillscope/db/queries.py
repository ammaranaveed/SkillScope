"""Read-only SQL queries used by the API (the data layer: no business logic here).

Supports filtered job retrieval, analytics data, source statistics
and synchronization history. Filter values are passed through
parameterized SQL queries, and job searches omit full descriptions.
"""

from __future__ import annotations

import sqlite3


def _escape_like(text: str) -> str:
    """Make user text safe inside a LIKE pattern (so '%' and '_' mean themselves)."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def query_jobs(
    conn: sqlite3.Connection,
    *,
    q: str | None = None,
    source: str | None = None,
    remote: bool | None = None,
    skill: str | None = None,
) -> list[sqlite3.Row]:
    """Jobs matching the filters, newest first. Descriptions are not selected on purpose."""
    where: list[str] = []
    params: list = []
    if q:
        where.append("title LIKE ? ESCAPE '\\'")
        params.append(f"%{_escape_like(q)}%")
    if source:
        where.append("source = ?")
        params.append(source)
    if remote is not None:
        where.append("remote = ?")
        params.append(int(remote))
    if skill:
        # skills are stored as 'a|b|c'; wrapping both sides in '|' matches whole skills only
        where.append("instr('|' || skills || '|', ?) > 0")
        params.append(f"|{skill}|")

    sql = (
        "SELECT id, source, title, company, location, remote, posted_at, url, skills, n_skills "
        "FROM jobs"
    )
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY posted_at IS NULL, posted_at DESC, id DESC"
    return conn.execute(sql, params).fetchall()


def job_rows_for_analytics(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT source, title, skills, n_skills, remote, posted_at FROM jobs"
    ).fetchall()


def source_stats(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT source, COUNT(*) AS jobs, "
        "SUM(CASE WHEN n_skills > 0 THEN 1 ELSE 0 END) AS with_skills, "
        "SUM(remote) AS remote_jobs, MIN(posted_at) AS first_posted, MAX(posted_at) AS last_posted "
        "FROM jobs GROUP BY source ORDER BY source"
    ).fetchall()


def latest_runs_by_source(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM sync_runs WHERE id IN (SELECT MAX(id) FROM sync_runs GROUP BY source)"
    ).fetchall()


def recent_sync_runs(conn: sqlite3.Connection, limit: int = 10) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT id, source, started_at, finished_at, status, fetched, inserted, "
        "already_known, invalid, error FROM sync_runs ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
