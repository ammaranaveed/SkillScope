"""Fetch job listings from the Remotive public API and normalise them.

Attribution: jobs come from Remotive (https://remotive.com). Remotive asks that every shown
listing links to its original Remotive URL and names Remotive as the source, and that its
jobs are not submitted to third-party sites. Therefore the raw data is kept only in the
local database and never committed to GitHub.
The API asks for at most about 4 requests per day: one sync makes exactly ONE request.
"""

from __future__ import annotations

from datetime import datetime, timezone

from skillscope.config import REMOTIVE_URL
from skillscope.etl.skill_extractor import SkillExtractor
from skillscope.etl.text import html_to_text
from skillscope.ingestion.http import FetchError, get_json

SOURCE_NAME = "remotive"
MAX_DESCRIPTION_CHARS = 20_000


def fetch_raw_jobs(session=None, get=get_json) -> list[dict]:
    """Download all active Remotive jobs with a single request."""
    payload = get(REMOTIVE_URL, session=session)
    jobs = payload.get("jobs") if isinstance(payload, dict) else None
    if not isinstance(jobs, list):
        raise FetchError("Unexpected Remotive response: no 'jobs' list found")
    return jobs


def _parse_publication_date(value) -> str | None:
    """Remotive sends dates like '2026-12-05T10:23:26' without a timezone: we assume UTC."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")


def normalize_job(raw: dict, extractor: SkillExtractor, fetched_at: str) -> dict | None:
    """Convert one raw Remotive job into our unified record (None if unusable).

    Skills come from the description only (see the note in ingestion/arbeitnow.py).
    The Remotive category is stored in 'tags'. All Remotive jobs are remote.
    """
    job_id = str(raw.get("id") or "").strip()
    title = html_to_text(raw.get("title"))
    url = str(raw.get("url") or "").strip()
    if not job_id or not title or not url:
        return None

    description = html_to_text(raw.get("description"))
    skills = extractor.extract(description)

    return {
        "source": SOURCE_NAME,
        "source_job_id": job_id,
        "title": title,
        "company": str(raw.get("company_name") or "").strip(),
        "location": str(raw.get("candidate_required_location") or "").strip(),
        "remote": True,
        "job_types": str(raw.get("job_type") or "").strip(),
        "tags": str(raw.get("category") or "").strip(),
        "posted_at": _parse_publication_date(raw.get("publication_date")),
        "url": url,
        "description": description[:MAX_DESCRIPTION_CHARS],
        "skills": "|".join(skills),
        "n_skills": len(skills),
        "fetched_at": fetched_at,
    }