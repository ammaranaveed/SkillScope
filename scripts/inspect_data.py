"""Inspect the raw dataset and save a text report.

Run from the project root:  python scripts/inspect_data.py

The report covers missing values, class imbalance, posting dates,
skill coverage, duplicates and potential target leakage.
Results are printed to the console and saved to data_inspection.txt.
The raw dataset is not modified.
"""
from __future__ import annotations

import sys
from collections import Counter

import pandas as pd

from skillscope.config import REPORTS_DIR
from skillscope.etl.loader import load_raw_jobs
from skillscope.etl.skills import parse_skill_list

REPORT_PATH = REPORTS_DIR / "data_inspection.txt"
_lines: list[str] = []


def out(text: str = "") -> None:
    """Print a line and remember it so it can be saved to the report file."""
    print(text)
    _lines.append(text)


def section(title: str) -> None:
    out()
    out("=" * 70)
    out(title)
    out("=" * 70)


def main() -> int:
    print("Loading dataset (this can take up to a minute)...")
    df = load_raw_jobs()

    section("1. SHAPE")
    out(f"Rows: {len(df):,}   Columns: {df.shape[1]}")

    section("2. MISSING VALUES (% of rows, per column)")
    missing = (df.isna().mean() * 100).round(1).sort_values(ascending=False)
    out(missing.to_string())

    section("3. TARGET CLASSES (job_title_short)")
    counts = df["job_title_short"].value_counts()
    class_table = pd.DataFrame(
        {"rows": counts, "percent": (counts / len(df) * 100).round(1)}
    )
    out(class_table.to_string())
    out(f"\nImbalance ratio (largest / smallest class): "
        f"{counts.max() / counts.min():.1f}")

    section("4. DATES (job_posted_date)")
    dates = df["job_posted_date"]
    out(f"Earliest: {dates.min()}")
    out(f"Latest:   {dates.max()}")
    out(f"Unreadable dates: {dates.isna().sum():,}")
    out("\nPostings per month:")
    out(dates.dt.to_period("M").value_counts().sort_index().to_string())

    section("5. SKILLS (job_skills)")
    skill_lists = df["job_skills"].map(parse_skill_list)
    n_skills = skill_lists.map(len)
    has_skills = n_skills > 0
    out(f"Rows with at least 1 skill: {has_skills.sum():,} "
        f"({has_skills.mean() * 100:.1f}%)")
    out(f"Average skills per row (rows that have skills): "
        f"{n_skills[has_skills].mean():.1f}")

    skill_counter = Counter(skill for lst in skill_lists for skill in lst)
    out(f"Unique skills in the whole dataset: {len(skill_counter):,}")
    out("\nTop 20 skills:")
    for skill, count in skill_counter.most_common(20):
        out(f"  {skill:<20} {count:>9,}")

    out("\n% of rows that have skills, per class:")
    coverage = (has_skills.groupby(df["job_title_short"]).mean() * 100).round(1)
    out(coverage.sort_values().to_string())

    section("6. DUPLICATES")
    dup_cols = ["job_title", "company_name", "job_location", "job_posted_date"]
    out(f"Fully identical rows: {df.duplicated().sum():,}")
    out(f"Same title+company+location+date: "
        f"{df.duplicated(subset=dup_cols).sum():,}")

    section("7. LEAKAGE CHECK: does job_title contain the label?")
    # Remove the 'Senior ' prefix so "Senior Data Engineer" is checked
    # against the words "data engineer".
    label_core = (
        df["job_title_short"].fillna("")
        .str.replace(r"^senior\s+", "", case=False, regex=True)
        .str.lower()
    )
    title_lower = df["job_title"].fillna("").str.lower()
    contains = pd.Series(
        [label in title for label, title in zip(label_core, title_lower)],
        index=df.index,
    )
    out(f"Overall: label words appear inside job_title in "
        f"{contains.mean() * 100:.1f}% of rows")
    out("\nPer class (% of rows whose title contains the label words):")
    per_class = (contains.groupby(df["job_title_short"]).mean() * 100).round(1)
    out(per_class.sort_values().to_string())

    section("8. OTHER COLUMNS")
    out(f"Remote jobs (job_work_from_home): "
        f"{df['job_work_from_home'].mean() * 100:.1f}%")
    out(f"Rows with yearly salary: "
        f"{df['salary_year_avg'].notna().mean() * 100:.1f}%")
    out("\nTop 10 countries:")
    out(df["job_country"].value_counts().head(10).to_string())

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(_lines), encoding="utf-8")
    print(f"\nReport saved to: {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
