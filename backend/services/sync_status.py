"""Data pipeline status: when each source was last synced and what happened."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.services.common import SOURCE_INFO, source_name
from backend.settings import Settings
from skillscope.db import queries
from skillscope.db.database import connect, last_successful_sync


def _hours_since(iso: str | None, now: datetime) -> float | None:
    if not iso:
        return None
    try:
        then = datetime.fromisoformat(iso)
    except ValueError:
        return None
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    return round((now - then).total_seconds() / 3600, 1)


def sync_status(settings: Settings, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    with connect(settings.db_path) as conn:
        stats = {row["source"]: row for row in queries.source_stats(conn)}
        latest = {row["source"]: row for row in queries.latest_runs_by_source(conn)}
        recent = queries.recent_sync_runs(conn, 10)
        names = set(SOURCE_INFO) | set(stats) | set(latest)
        success = {name: last_successful_sync(conn, name) for name in names}

    sources = []
    for name in sorted(names):
        stat = stats.get(name)
        run = latest.get(name)
        sources.append(
            {
                "source": name,
                "name": source_name(name),
                "url": SOURCE_INFO.get(name, {}).get("url", ""),
                "jobs": int(stat["jobs"]) if stat else 0,
                "last_successful_sync": success[name],
                "hours_since_last_success": _hours_since(success[name], now),
                "last_run_status": run["status"] if run else None,
                "last_run_error": run["error"] if run else None,
            }
        )
    return {
        "sources": sources,
        "recent_runs": [dict(row) for row in recent],
        "total_jobs": sum(item["jobs"] for item in sources),
    }