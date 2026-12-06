"""Fetch live jobs from Arbeitnow, normalise them and store them in SQLite.

Run from the project root:  python scripts/sync_arbeitnow.py
Options:                    --max-pages 3   (default; keep it small and polite)

Jobs data: Arbeitnow (https://www.arbeitnow.com). Keep the source link when displaying jobs.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter

from skillscope.db.database import (
    connect,
    count_jobs,
    finish_sync_run,
    save_jobs,
    start_sync_run,
    utc_now,
)
from skillscope.etl.skill_extractor import SkillExtractor
from skillscope.ingestion.arbeitnow import SOURCE_NAME, fetch_raw_jobs, normalize_job
from skillscope.ingestion.http import FetchError
from skillscope.ml.predict import known_skills, load_model


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-pages", type=int, default=3)
    args = parser.parse_args()

    # The skills we look for are the ones the trained model knows.
    try:
        vocabulary = known_skills(load_model("skills_only"))
    except FileNotFoundError as error:
        print(f"ERROR: {error}")
        return 1
    extractor = SkillExtractor(vocabulary)
    print(f"Skill vocabulary: {len(vocabulary)} skills (from the skills_only model)")

    with connect() as conn:
        run_id = start_sync_run(conn, SOURCE_NAME, utc_now())
        try:
            print(f"Fetching up to {args.max_pages} page(s) from Arbeitnow...")
            raw_jobs = fetch_raw_jobs(max_pages=args.max_pages)

            fetched_at = utc_now()
            jobs: list[dict] = []
            seen: set[str] = set()
            invalid = 0
            for raw in raw_jobs:
                job = normalize_job(raw, extractor, fetched_at)
                if job is None:
                    invalid += 1
                elif job["source_job_id"] not in seen:  # same job twice in one download
                    seen.add(job["source_job_id"])
                    jobs.append(job)

            result = save_jobs(conn, jobs, fetched_at)
            finish_sync_run(
                conn, run_id, utc_now(), "success",
                fetched=len(raw_jobs), invalid=invalid, **result,
            )
        except FetchError as error:
            finish_sync_run(conn, run_id, utc_now(), "failed", error=str(error))
            print(f"SYNC FAILED: {error}")
            return 1
        except Exception as error:  # a bug: record it, then show the full traceback
            finish_sync_run(conn, run_id, utc_now(), "failed", error=repr(error))
            raise

        with_skills = sum(1 for job in jobs if job["n_skills"] > 0)
        top_skills = Counter(s for job in jobs for s in job["skills"].split("|") if s)

        print("\nSYNC SUMMARY")
        print(f"  Downloaded:        {len(raw_jobs)}")
        print(f"  Invalid (skipped): {invalid}")
        print(f"  Newly stored:      {result['inserted']}")
        print(f"  Already known:     {result['already_known']}")
        if jobs:
            print(f"  Jobs with >= 1 recognised skill: {with_skills} of {len(jobs)} "
                  f"({with_skills / len(jobs) * 100:.0f}%)")
        print(f"  Top skills found:  {top_skills.most_common(10)}")
        print("\nSample (title -> skills):")
        for job in jobs[:5]:
            print(f"  {job['title'][:55]:<55} -> {job['skills'] or '-'}")
        print(f"\nTotal jobs in database: {count_jobs(conn, SOURCE_NAME)}")
        print("Source: Arbeitnow (https://www.arbeitnow.com)")
    return 0


if __name__ == "__main__":
    sys.exit(main())