"""Clean the raw dataset, save it, and preview the train/test split.

Run from the project root:  python scripts/prepare_data.py

The complete cleaned dataset is saved before filtering for modelling.
Only postings with available skills are used for the time-based
train/test split preview. Class distributions are printed to help
identify differences between training and testing data.
"""

from __future__ import annotations

import sys

import pandas as pd

from skillscope.config import CLEAN_CSV
from skillscope.etl.clean import clean_jobs
from skillscope.etl.loader import load_raw_jobs
from skillscope.ml.split import time_split


def main() -> int:
    print("Loading raw dataset (about a minute)...")
    raw = load_raw_jobs()
    print(f"Raw rows:                  {len(raw):>9,}")

    clean = clean_jobs(raw)
    print(f"After cleaning/dedup:      {len(clean):>9,}  (removed {len(raw) - len(clean):,})")

    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(CLEAN_CSV, index=False)
    print(f"Saved: {CLEAN_CSV}")

    # The skills model can only use rows that list at least one skill.
    modelling = clean[clean["has_skills"]]
    print(f"Rows with skills (usable): {len(modelling):>9,}")

    train, test = time_split(modelling)
    for name, part in (("Train", train), ("Test", test)):
        first = part["job_posted_date"].min().date()
        last = part["job_posted_date"].max().date()
        print(f"{name}: {len(part):>9,} rows  ({first} to {last})")

    # Compare class shares: a big difference would mean the future looks different.
    dist = pd.DataFrame(
        {
            "train_%": train["job_title_short"].value_counts(normalize=True).mul(100).round(1),
            "test_%": test["job_title_short"].value_counts(normalize=True).mul(100).round(1),
        }
    )
    print("\nClass share in train vs test:")
    print(dist.sort_values("train_%", ascending=False).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
