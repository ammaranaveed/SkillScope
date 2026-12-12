"""Job search for the Explore Jobs page."""

from __future__ import annotations

from collections import Counter

from backend.schemas import JobItem, JobsPage
from backend.services.common import (
    FAMILIES,
    attribution,
    role_family,
    source_name,
    split_skills,
)
from backend.settings import Settings
from skillscope.db import queries
from skillscope.db.database import connect
from skillscope.etl.skills import canonical_skill


def _item(row, family: str | None) -> JobItem:
    return JobItem(
        id=row["id"],
        source=row["source"],
        source_name=source_name(row["source"]),
        title=row["title"],
        company=row["company"] or "",
        location=row["location"] or "",
        remote=bool(row["remote"]),
        posted_at=row["posted_at"],
        url=row["url"],
        skills=split_skills(row["skills"]),
        n_skills=row["n_skills"],
        role_family=family,
    )


def list_jobs(
    settings: Settings,
    *,
    q: str | None,
    source: str | None,
    remote: bool | None,
    skill: str | None,
    family: str | None,
    limit: int,
    offset: int,
) -> JobsPage:
    skill_key = canonical_skill(skill.strip().lower()) if skill and skill.strip() else None
    with connect(settings.db_path) as conn:
        rows = queries.query_jobs(
            conn, q=(q or "").strip() or None, source=source, remote=remote, skill=skill_key
        )

    # The role family is computed from the title, so this filter runs here, not in SQL.
    selected = []
    for row in rows:
        row_family = role_family(row["title"])
        if family and row_family != family:
            continue
        selected.append((row, row_family))

    items = [_item(row, row_family) for row, row_family in selected[offset : offset + limit]]
    return JobsPage(
        total=len(selected),
        limit=limit,
        offset=offset,
        items=items,
        attribution=attribution(item.source for item in items),
    )


def filter_options(settings: Settings) -> dict:
    with connect(settings.db_path) as conn:
        stats = queries.source_stats(conn)
        rows = queries.job_rows_for_analytics(conn)
    skills = Counter(skill for row in rows for skill in split_skills(row["skills"]))
    return {
        "sources": [
            {"source": row["source"], "name": source_name(row["source"]), "jobs": int(row["jobs"])}
            for row in stats
        ],
        "families": FAMILIES,
        "top_skills": [skill for skill, _ in skills.most_common(30)],
        "attribution": attribution(row["source"] for row in stats),
    }