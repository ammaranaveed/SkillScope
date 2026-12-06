"""The shared sync workflow: fetch -> normalise -> de-duplicate -> store -> log."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable

from skillscope.db.database import finish_sync_run, save_jobs, start_sync_run, utc_now
from skillscope.etl.skill_extractor import SkillExtractor


@dataclass
class SyncResult:
    source: str
    fetched: int
    invalid: int
    inserted: int
    already_known: int
    jobs: list[dict] = field(default_factory=list)


def is_too_soon(last_iso: str | None, now_iso: str, min_hours: float) -> bool:
    """True if the last successful sync was less than `min_hours` ago."""
    if not last_iso:
        return False
    gap = datetime.fromisoformat(now_iso) - datetime.fromisoformat(last_iso)
    return gap < timedelta(hours=min_hours)


def sync_source(
    conn: sqlite3.Connection,
    source: str,
    fetch: Callable[[], list[dict]],
    normalize: Callable[[dict, SkillExtractor, str], dict | None],
    extractor: SkillExtractor,
    now: Callable[[], str] = utc_now,
) -> SyncResult:
    """Run one sync. Every run is logged; on failure the error is logged and re-raised."""
    run_id = start_sync_run(conn, source, now())
    try:
        raw_jobs = fetch()
        fetched_at = now()

        jobs: list[dict] = []
        seen: set[str] = set()
        invalid = 0
        for raw in raw_jobs:
            job = normalize(raw, extractor, fetched_at)
            if job is None:
                invalid += 1
            elif job["source_job_id"] not in seen:  # the same job twice in one download
                seen.add(job["source_job_id"])
                jobs.append(job)

        saved = save_jobs(conn, jobs, fetched_at)
    except Exception as error:
        finish_sync_run(conn, run_id, now(), "failed", error=f"{type(error).__name__}: {error}")
        raise

    finish_sync_run(
        conn, run_id, now(), "success", fetched=len(raw_jobs), invalid=invalid, **saved
    )
    return SyncResult(
        source=source,
        fetched=len(raw_jobs),
        invalid=invalid,
        inserted=saved["inserted"],
        already_known=saved["already_known"],
        jobs=jobs,
    )