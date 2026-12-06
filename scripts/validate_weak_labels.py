"""Check the weak-label rules against the 2023 dataset (training period only).

Run from the project root:  python scripts/validate_weak_labels.py

The dataset's own label (job_title_short) is itself derived from the title, so this measures
how closely our rules follow the dataset's labelling convention, not an absolute truth.
The Oct-Dec test period is never used here.

Output: reports/weak_label_validation.txt (readable) and .json (read by later scripts, so the
list of 'reliable' families comes from measured precision, not from a hand-typed list).
"""

from __future__ import annotations

import json
import sys

import pandas as pd

from skillscope.config import RANDOM_STATE, REPORTS_DIR
from skillscope.etl.clean import load_clean_jobs
from skillscope.ml.labels import to_family
from skillscope.ml.split import time_split
from skillscope.ml.weak_labels import RULES_VERSION, weak_label

REPORT_PATH = REPORTS_DIR / "weak_label_validation.txt"
JSON_PATH = REPORTS_DIR / "weak_label_validation.json"
MIN_PRECISION = 90.0  # a family counts as 'reliable' only at or above this agreement (%)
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
    precision = agree.groupby(covered["rule"]).mean().mul(100).round(1)

    out(f"Weak-label rules version: {RULES_VERSION}")
    out(f"Rows checked (training period Jan-Sep 2023): {len(train):,}")

    section("1. COVERAGE: how often does a rule fire? (% per true family)")
    coverage = train["rule"].notna().groupby(train["truth"]).mean().mul(100).round(1)
    out(coverage.sort_values().to_string())

    section("2. PRECISION: when a rule fires, does the dataset agree?")
    table = pd.DataFrame({"rows": covered["rule"].value_counts(), "agree_%": precision})
    out(table.to_string())
    out(f"\nRules fire on {len(covered):,} of {len(train):,} rows "
        f"({len(covered) / len(train) * 100:.1f}%); "
        f"they agree with the dataset on {agree.mean() * 100:.1f}% of those.")

    section("3. MOST COMMON DISAGREEMENTS (rule says, dataset says)")
    pairs = covered.loc[~agree].groupby(["rule", "truth"]).size().sort_values(ascending=False)
    out(pairs.head(12).to_string())

    section("4. TITLES BEHIND THE 6 BIGGEST DISAGREEMENTS (lower-cased)")
    for (rule, truth), count in pairs.head(6).items():
        out(f"\nrule={rule} | dataset={truth} ({count:,} rows). Most common titles:")
        subset = covered[(covered["rule"] == rule) & (covered["truth"] == truth)]
        for title, n in subset["job_title"].str.lower().str.strip().value_counts().head(6).items():
            out(f"  {n:>6,}  {title[:70]}")

    reliable = sorted(precision[precision >= MIN_PRECISION].index)
    unvalidated = sorted(precision[precision < MIN_PRECISION].index)
    section(f"5. RELIABILITY (precision >= {MIN_PRECISION:.0f}%)")
    out("Reliable:    " + (", ".join(reliable) or "-"))
    out("Unvalidated: " + (", ".join(unvalidated) or "-"))

    # Terminal only: random examples.
    wrong = covered.loc[~agree]
    print("\n20 random disagreements (terminal only):")
    for row in wrong.sample(n=min(20, len(wrong)), random_state=RANDOM_STATE).itertuples():
        print(f"  rule={row.rule:<26} dataset={row.truth:<26} {row.job_title[:55]}")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(_lines), encoding="utf-8")
    JSON_PATH.write_text(
        json.dumps(
            {
                "rules_version": RULES_VERSION,
                "checked_rows": int(len(train)),
                "min_precision": MIN_PRECISION,
                "precision": {family: float(value) for family, value in precision.items()},
                "reliable": reliable,
                "unvalidated": unvalidated,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nSaved: {REPORT_PATH.name} and {JSON_PATH.name} in {REPORTS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())