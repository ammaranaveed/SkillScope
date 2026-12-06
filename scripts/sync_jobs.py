"""Fetch live jobs, normalise them and store them in SQLite.

Run from the project root:
    python scripts/sync_jobs.py                                 (both sources)
    python scripts/sync_jobs.py --source arbeitnow --max-pages 10
    python scripts/sync_jobs.py --source remotive

Remotive asks for at most about 4 requests a day, so it is skipped when it was synced
successfully within the last 6 hours (override with --force).
Attribution: Arbeitnow (https://www.arbeitnow.com), Remotive (https://remotive.com).
Keep the source name and original link whenever jobs are shown.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from functools import partial

from skillscope.db.database import connect, count_jobs, last_successful_sync, utc_now
from skillscope.etl.skill_extractor import SkillExtractor
from skillscope.ingestion import arbeitnow, remotive
from skillscope.ingestion.http import FetchError
from skillscope.ingestion.sync import SyncResult, is_too_soon, sync_source
from skillscope.ml.predict import known_skills, load_model

SOURCES = {"arbeitnow": arbeitnow, "remotive": remotive}
MIN_HOURS_BETWEEN_SYNCS = {"remotive": 6.0}


def print_summary(result: SyncResult) -> None:
    jobs = result.jobs
    with_skills = sum(1 for job in jobs if job["n_skills"] > 0)
    top_skills = Counter(s for job in jobs for s in job["skills"].split("|") if s)

    print(f"\n[{result.source}] SYNC SUMMARY")
    print(f"  Downloaded:        {result.fetched}")
    print(f"  Invalid (skipped): {result.invalid}")
    print(f"  Newly stored:      {result.inserted}")
    print(f"  Already known:     {result.already_known}")
    if jobs:
        print(f"  Jobs with >= 1 recognised skill: {with_skills} of {len(jobs)} "
              f"({with_skills / len(jobs) * 100:.0f}%)")
    print(f"  Top skills found:  {top_skills.most_common(10)}")
    print("  Sample (title -> skills):")
    for job in jobs[:5]:
        print(f"    {job['title'][:55]:<55} -> {job['skills'] or '-'}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=[*SOURCES, "all"], default="all")
    parser.add_argument("--max-pages", type=int, default=3, help="Arbeitnow pages to download")
    parser.add_argument("--force", action="store_true", help="ignore the minimum gap between syncs")
    args = parser.parse_args()
    selected = list(SOURCES) if args.source == "all" else [args.source]

    try:
        vocabulary = known_skills(load_model("skills_only"))
    except FileNotFoundError as error:
        print(f"ERROR: {error}")
        return 1
    extractor = SkillExtractor(vocabulary)
    print(f"Skill vocabulary: {len(vocabulary)} skills (from the skills_only model)")

    exit_code = 0
    with connect() as conn:
        for name in selected:
            if name in MIN_HOURS_BETWEEN_SYNCS and not args.force:
                last = last_successful_sync(conn, name)
                if is_too_soon(last, utc_now(), MIN_HOURS_BETWEEN_SYNCS[name]):
                    print(f"\n[{name}] skipped: last successful sync was {last}. "
                          f"This source asks for few requests per day (use --force to override).")
                    continue

            if name == "arbeitnow":
                fetch = partial(arbeitnow.fetch_raw_jobs, max_pages=args.max_pages)
            else:
                fetch = remotive.fetch_raw_jobs

            print(f"\n[{name}] fetching...")
            try:
                result = sync_source(conn, name, fetch, SOURCES[name].normalize_job, extractor)
            except FetchError as error:
                print(f"[{name}] SYNC FAILED: {error}")
                exit_code = 1
                continue
            print_summary(result)

        print("\nJobs in database:")
        for name in SOURCES:
            print(f"  {name}: {count_jobs(conn, name):,}")
        print(f"  total: {count_jobs(conn):,}")

    print("\nSources: Arbeitnow (https://www.arbeitnow.com), Remotive (https://remotive.com)")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())