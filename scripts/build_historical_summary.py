"""Build reports/historical_summary.json: aggregate 2023 numbers for the dashboard.

Run from the project root:  python scripts/build_historical_summary.py
(needs data/processed/jobs_clean.csv from scripts/prepare_data.py)
Only aggregate numbers are saved, so the file is small and safe to commit.

The report includes a UTC generation timestamp.
Running the script again overwrites the previous summary file.
"""

from __future__ import annotations

import json
import sys

from skillscope.config import REPORTS_DIR
from skillscope.db.database import utc_now
from skillscope.etl.clean import load_clean_jobs
from skillscope.etl.summary import build_historical_summary

OUTPUT = REPORTS_DIR / "historical_summary.json"


def main() -> int:
    print("Loading the cleaned dataset (about a minute)...")
    summary = build_historical_summary(load_clean_jobs())
    summary["generated_at"] = utc_now()

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    totals = summary["totals"]
    print(f"Rows: {totals['rows']:,} | with skills: {totals['rows_with_skills']:,}")
    print("Top 5 skills:", [(s["skill"], s["count"]) for s in summary["top_skills"][:5]])
    print("Top 3 skill pairs:", [(tuple(p["pair"]), p["count"]) for p in summary["top_pairs"][:3]])
    print(f"Saved: {OUTPUT} ({OUTPUT.stat().st_size / 1000:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
