"""Dashboard numbers: the live snapshot (SQLite) and the 2023 history (saved summary).

Live statistics are calculated from stored job listings.
Historical statistics are loaded from the generated JSON report.
Live skill shares use jobs with available skills as their denominator.
Historical trends cover 2023 only, not the live snapshot.
"""

from __future__ import annotations

from collections import Counter

from backend.services.common import (
    SOURCE_INFO,
    attribution,
    role_family,
    source_name,
    split_skills,
)
from backend.services.reports import ReportMissing, read_json_report
from backend.settings import Settings
from skillscope.db import queries
from skillscope.db.database import connect, last_successful_sync

HISTORICAL_FILE = "historical_summary.json"
HISTORICAL_HINT = "Run: python scripts/build_historical_summary.py"
LIVE_NOTE = (
    "Live data is a short snapshot from job boards (the posting dates are shown on the Overview page), "
    "so no live trend is shown."
)


def _top_skills(counter: Counter, base: int, limit: int) -> list[dict]:
    return [
        {"skill": skill, "count": count, "share": round(count / base, 4) if base else 0.0}
        for skill, count in counter.most_common(limit)
    ]


def _live_summary(settings: Settings, top_n: int) -> dict:
    with connect(settings.db_path) as conn:
        stats = queries.source_stats(conn)
        rows = queries.job_rows_for_analytics(conn)
        last_success = {row["source"]: last_successful_sync(conn, row["source"]) for row in stats}

    total = len(rows)
    with_skills = sum(1 for row in rows if row["n_skills"] > 0)
    remote = sum(1 for row in rows if row["remote"])
    families = Counter(f for f in (role_family(row["title"]) for row in rows) if f)
    labelled = sum(families.values())
    skills = Counter(skill for row in rows for skill in split_skills(row["skills"]))
    posted = [row["posted_at"] for row in rows if row["posted_at"]]

    return {
        "total_jobs": total,
        "by_source": [
            {
                "source": row["source"],
                "name": source_name(row["source"]),
                "url": SOURCE_INFO.get(row["source"], {}).get("url", ""),
                "jobs": int(row["jobs"]),
                "with_skills": int(row["with_skills"] or 0),
                "remote_jobs": int(row["remote_jobs"] or 0),
                "first_posted": row["first_posted"],
                "last_posted": row["last_posted"],
            }
            for row in stats
        ],
        "jobs_with_skills": with_skills,
        "share_with_skills": round(with_skills / total, 4) if total else 0.0,
        "remote_share": round(remote / total, 4) if total else 0.0,
        "posted_range": {"from": min(posted), "to": max(posted)} if posted else None,
        "role_families": [{"label": label, "count": count} for label, count in families.most_common()],
        "labelled_jobs": labelled,
        "outside_families": total - labelled,
        "top_skills": _top_skills(skills, with_skills, top_n),
        "skill_share_base": "jobs_with_skills",
        "last_successful_sync": last_success,
    }


def overview(settings: Settings) -> dict:
    live = _live_summary(settings, top_n=10)
    historical = None
    try:
        summary = read_json_report(settings.reports_dir, HISTORICAL_FILE, HISTORICAL_HINT)
        keys = ("source", "period", "totals", "class_counts", "family_counts", "monthly_postings")
        historical = {key: summary.get(key) for key in keys}
    except ReportMissing:
        pass  # the live part is still useful without the 2023 summary
    return {
        "live": live,
        "historical": historical,
        "attribution": attribution(item["source"] for item in live["by_source"]),
        "notes": [LIVE_NOTE],
    }


def skills_overview(settings: Settings) -> dict:
    summary = read_json_report(settings.reports_dir, HISTORICAL_FILE, HISTORICAL_HINT)
    live = _live_summary(settings, top_n=30)
    return {
        "historical": {
            "period": summary.get("period"),
            "top_skills": summary.get("top_skills", []),
            "top_pairs": summary.get("top_pairs", []),
            "by_family": summary.get("by_family", {}),
        },
        "live": {
            "jobs_with_skills": live["jobs_with_skills"],
            "skill_share_base": live["skill_share_base"],
            "top_skills": live["top_skills"],
        },
        "attribution": attribution(item["source"] for item in live["by_source"]),
        "notes": [LIVE_NOTE],
    }


def trends(settings: Settings) -> dict:
    summary = read_json_report(settings.reports_dir, HISTORICAL_FILE, HISTORICAL_HINT)
    return {
        "period": summary.get("period"),
        "monthly_postings": summary.get("monthly_postings", []),
        "monthly_skill_share": summary.get("monthly_skill_share", {}),
        "note": "These trends cover 2023 only. " + LIVE_NOTE,
    }
