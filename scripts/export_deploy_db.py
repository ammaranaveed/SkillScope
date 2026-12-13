"""Make a small copy of the live-jobs database for the online demo (Render free tier).

Run from the project root:  python scripts/export_deploy_db.py
Output: deploy/skillscope_deploy.db  (committed to Git on purpose)

The copy contains only Arbeitnow postings WITHOUT their long descriptions (the API never shows
them), plus the Arbeitnow sync history. Remotive jobs are left out on purpose: Remotive asks that
its listings are not republished, and this file goes into a public repository.
"""

from __future__ import annotations

import sqlite3
import sys

from skillscope.config import DB_PATH, PROJECT_ROOT

OUTPUT = PROJECT_ROOT / "deploy" / "skillscope_deploy.db"
KEEP_SOURCES = ("arbeitnow",)


def main() -> int:
    if not DB_PATH.exists():
        print(f"ERROR: {DB_PATH} not found. Run first: python scripts/sync_jobs.py")
        return 1

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists():
        OUTPUT.unlink()

    source = sqlite3.connect(DB_PATH)
    target = sqlite3.connect(OUTPUT)
    try:
        source.backup(target)  # an exact copy first, then it is trimmed
    finally:
        source.close()

    marks = ",".join("?" for _ in KEEP_SOURCES)
    with target:
        target.execute(f"DELETE FROM jobs WHERE source NOT IN ({marks})", KEEP_SOURCES)
        target.execute(f"DELETE FROM sync_runs WHERE source NOT IN ({marks})", KEEP_SOURCES)
        target.execute("UPDATE jobs SET description = ''")
    target.execute("VACUUM")  # give the freed space back, so the file really shrinks

    rows = target.execute("SELECT source, COUNT(*) FROM jobs GROUP BY source").fetchall()
    newest = target.execute("SELECT MAX(posted_at) FROM jobs").fetchone()[0]
    target.close()

    print(f"Original database: {DB_PATH.stat().st_size / 1_000_000:.1f} MB")
    print(f"Deploy database:   {OUTPUT.stat().st_size / 1_000_000:.1f} MB  -> {OUTPUT}")
    print("Jobs kept:", ", ".join(f"{name}: {count:,}" for name, count in rows) or "none")
    print(f"Newest posting in the snapshot: {newest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())