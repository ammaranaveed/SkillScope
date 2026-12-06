"""Inspect the live jobs stored in SQLite. No internet needed.

Run from the project root:  python scripts/inspect_live_data.py
Only aggregate numbers are saved to the report file (no job titles or companies).
"""

from __future__ import annotations

import sys

import pandas as pd

from skillscope.config import REPORTS_DIR
from skillscope.db.database import connect
from skillscope.ml.weak_labels import RULES_VERSION, weak_label

REPORT_PATH = REPORTS_DIR / "live_data_inspection.txt"
_lines: list[str] = []


def out(text: str = "") -> None:
    """Print a line AND keep it for the report file."""
    print(text)
    _lines.append(text)


def section(title: str) -> None:
    out()
    out("=" * 70)
    out(title)
    out("=" * 70)


def main() -> int:
    with connect() as conn:
        df = pd.read_sql_query(
            "SELECT source, title, location, remote, posted_at, skills, n_skills FROM jobs",
            conn,
        )
    if df.empty:
        print("The database has no jobs yet. Run: python scripts/sync_arbeitnow.py")
        return 1

    df["posted_at"] = pd.to_datetime(df["posted_at"], errors="coerce", utc=True)
    df["family"] = df["title"].map(weak_label)
    has_skills = df["n_skills"] > 0

    section("1. OVERVIEW")
    out(f"Jobs in database: {len(df):,}")
    out(df["source"].value_counts().to_string())
    out(f"Posted between: {df['posted_at'].min()} and {df['posted_at'].max()}")
    out(f"Remote jobs: {df['remote'].mean() * 100:.1f}%")
    out("\nTop locations:")
    out(df["location"].replace("", "(empty)").value_counts().head(8).to_string())

    section("2. SKILLS")
    out(f"Jobs with >= 1 recognised skill: {has_skills.sum():,} ({has_skills.mean() * 100:.1f}%)")
    out(f"Average skills (jobs that have skills): {df.loc[has_skills, 'n_skills'].mean():.1f}")

    section(f"3. WEAK LABELS FROM TITLES (rules {RULES_VERSION})")
    labelled = df[df["family"].notna()]
    usable = labelled[labelled["n_skills"] > 0]
    out(f"Titles matched by a rule: {len(labelled):,} of {len(df):,} "
        f"({len(labelled) / len(df) * 100:.1f}%)")
    table = pd.DataFrame(
        {
            "labelled": labelled["family"].value_counts(),
            "with_skills": usable["family"].value_counts(),
        }
    ).fillna(0).astype(int)
    out(table.to_string())
    out(f"\nLabelled AND with >= 1 skill (usable for the skills-only test): {len(usable):,}")

    # --- terminal only (not saved): to refine the rules with real titles ---
    print("\nSample titles per family (terminal only, not saved to the report):")
    for family in labelled["family"].value_counts().index:
        for _, row in labelled[labelled["family"] == family].head(3).iterrows():
            print(f"  [{family}] {row['title'][:55]} -> {row['skills'] or '-'}")

    pattern = r"data|daten|analy|machine|\bai\b|\bml\b|engineer|ingenieur|developer|entwickler|devops|cloud"
    missed = df[df["family"].isna() & df["title"].str.contains(pattern, case=False, regex=True)]
    print(f"\n{len(missed)} unlabelled titles contain a data/engineering word. First 15:")
    for title in missed["title"].head(15):
        print(f"  {title[:70]}")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(_lines), encoding="utf-8")
    print(f"\nReport saved to: {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())