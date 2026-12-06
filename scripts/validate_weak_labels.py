"""Check the weak-label rules against the 2023 dataset (training period only).

Run from the project root:  python scripts/validate_weak_labels.py

The dataset's own label (job_title_short) is itself derived from the title, so this measures
how closely our rules follow the dataset's labelling convention, not an absolute truth.
The Oct-Dec test period is never used here.
"""

from __future__ import annotations

import sys

import pandas as pd

from skillscope.config import RANDOM_STATE, REPORTS_DIR
from skillscope.etl.clean import load_clean_jobs
from skillscope.ml.labels import to_family
from skillscope.ml.split import time_split
from skillscope.ml.weak_labels import RULES_VERSION, weak_label

REPORT_PATH = REPORTS_DIR / "weak_label_validation.txt"
_lines: list[str] = []


def out(text: str = "") -> None:
    print(text)
    _lines.append(text)


def section(title: str) -> None:
    out()
    out("=" * 70)
    out(title)
    out("=" * 70)


def main() -> int:
    train, _test_discarded = time_split(load_clean_jobs())  # the test period is thrown away

    # Many titles repeat, so label each distinct title once.
    lookup = {title: weak_label(title) for title in train["job_title"].unique()}
    train = train.assign(
        rule=train["job_title"].map(lookup),
        truth=to_family(train["job_title_short"]),
    )
    covered = train[train["rule"].notna()]
    agree = covered["rule"] == covered["truth"]

    out(f"Weak-label rules version: {RULES_VERSION}")
    out(f"Rows checked (training period Jan-Sep 2023): {len(train):,}")

    section("1. COVERAGE: how often does a rule fire? (% per true family)")
    coverage = train["rule"].notna().groupby(train["truth"]).mean().mul(100).round(1)
    out(coverage.sort_values().to_string())

    section("2. PRECISION: when a rule fires, does the dataset agree?")
    table = pd.DataFrame(
        {
            "rows": covered["rule"].value_counts(),
            "agree_%": agree.groupby(covered["rule"]).mean().mul(100).round(1),
        }
    )
    out(table.to_string())
    out(f"\nRules fire on {len(covered):,} of {len(train):,} rows "
        f"({len(covered) / len(train) * 100:.1f}%); "
        f"they agree with the dataset on {agree.mean() * 100:.1f}% of those.")

    section("3. MOST COMMON DISAGREEMENTS (rule says, dataset says)")
    pairs = covered.loc[~agree].groupby(["rule", "truth"]).size()
    out(pairs.sort_values(ascending=False).head(12).to_string())

    # Terminal only (not saved): look at real examples of disagreement.
    wrong = covered.loc[~agree]
    print("\n20 random disagreements (terminal only):")
    for row in wrong.sample(n=min(20, len(wrong)), random_state=RANDOM_STATE).itertuples():
        print(f"  rule={row.rule:<26} dataset={row.truth:<26} {row.job_title[:55]}")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(_lines), encoding="utf-8")
    print(f"\nReport saved to: {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())