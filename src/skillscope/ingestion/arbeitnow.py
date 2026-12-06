"""Fetch job listings from the Arbeitnow public API and normalise them.

Attribution: job data comes from Arbeitnow (https://www.arbeitnow.com).
Always keep the 'source' and 'url' fields and link back when listings are displayed.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone

from skillscope.config import ARBEITNOW_URL
from skillscope.etl.skill_extractor import SkillExtractor
from skillscope.etl.text import html_to_text
from skillscope.ingestion.http import FetchError, get_json

SOURCE_NAME = "arbeitnow"
MAX_DESCRIPTION_CHARS = 20_000  # keep the database small


def fetch_raw_jobs(
    max_pages: int = 3,
    session=None,
    pause_seconds: float = 1.0,
    get=get_json,
    sleep=time.sleep,
) -> list[dict]:
    """Download up to `max_pages` pages of raw jobs (one second pause between pages)."""
    jobs: list[dict] = []
    for page in range(1, max_pages + 1):
        payload = get(ARBEITNOW_URL, params={"page": page}, session=session)
        items = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(items, list):
            raise FetchError("Unexpected Arbeitnow response: no 'data' list found")
        if not items:  # an empty page means there is nothing more
            break
        jobs.extend(items)

        # Stop early if the API says there is no next page.
        links = payload.get("links")
        if isinstance(links, dict) and not links.get("next"):
            break
        if page < max_pages:
            sleep(pause_seconds)
    return jobs


def normalize_job(raw: dict, extractor: SkillExtractor, fetched_at: str) -> dict | None:
    """Convert one raw Arbeitnow job into our unified record.

    Returns None when the record is unusable (no id, title or link).
    Skills are extracted from the DESCRIPTION only (not the title), so the skills
    stay independent of any label we later derive from the title.
    """
    slug = str(raw.get("slug") or "").strip()
    title = html_to_text(raw.get("title"))
    url = str(raw.get("url") or "").strip()
    if not slug or not title or not url:
        return None

    description = html_to_text(raw.get("description"))
    skills = extractor.extract(description)

    created = raw.get("created_at")  # Unix timestamp in seconds
    posted_at = None
    if isinstance(created, (int, float)) and created > 0:
        posted_at = datetime.fromtimestamp(created, tz=timezone.utc).isoformat(timespec="seconds")

    return {
        "source": SOURCE_NAME,
        "source_job_id": slug,
        "title": title,
        "company": str(raw.get("company_name") or "").strip(),
        "location": str(raw.get("location") or "").strip(),
        "remote": bool(raw.get("remote")),
        "job_types": "|".join(str(item) for item in (raw.get("job_types") or [])),
        "tags": "|".join(str(item) for item in (raw.get("tags") or [])),
        "posted_at": posted_at,
        "url": url,
        "description": description[:MAX_DESCRIPTION_CHARS],
        "skills": "|".join(skills),
        "n_skills": len(skills),
        "fetched_at": fetched_at,
    }