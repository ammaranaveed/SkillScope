"""Clean the raw historical dataset for machine learning."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from skillscope.config import CLEAN_CSV
from skillscope.etl.skills import parse_skill_list

# Skills are stored as one text cell, e.g. "python|sql|power bi".
SKILL_SEPARATOR = "|"

# Columns we keep. Salary columns are more than 95% empty, so we drop them.
KEEP_COLUMNS = [
    "job_title_short",
    "job_title",
    "job_location",
    "job_country",
    "job_schedule_type",
    "job_work_from_home",
    "job_posted_date",
    "company_name",
    "job_via",
    "job_skills",
]

# Two rows with the same values here are the same posting seen on two job boards.
DUPLICATE_KEY = ["job_title", "company_name", "job_location", "job_posted_date"]


def clean_jobs(df: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy of the raw jobs table.

    Steps: keep useful columns, drop rows without label/title/date, remove
    duplicate postings, normalise skills into one text column, add helper columns.

    The input must contain all KEEP_COLUMNS, and job_posted_date must
    be datetime-like for monthly feature extraction.
    The original input DataFrame is not modified.
    """
    out = df[KEEP_COLUMNS].copy()

    # Without a label, title or date a row cannot be used for training or splitting.
    out = out.dropna(subset=["job_title_short", "job_title", "job_posted_date"])
    out["job_title"] = out["job_title"].str.strip()

    out = out.drop_duplicates(subset=DUPLICATE_KEY)

    # "['Python', 'sql', 'python']" -> ["python", "sql"] -> "python|sql"
    skill_lists = out["job_skills"].map(parse_skill_list)
    out["skills"] = skill_lists.map(SKILL_SEPARATOR.join)
    out["n_skills"] = skill_lists.map(len)
    out["has_skills"] = out["n_skills"] > 0
    out = out.drop(columns=["job_skills"])

    out["posted_month"] = out["job_posted_date"].dt.to_period("M").astype(str)
    return out.reset_index(drop=True)


def load_clean_jobs(path: Path = CLEAN_CSV) -> pd.DataFrame:
    """Read the cleaned CSV written by scripts/prepare_data.py."""
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run: python scripts/prepare_data.py"
        )
    df = pd.read_csv(path, parse_dates=["job_posted_date"])
    # An empty skills cell is saved as blank and read back as NaN; restore "".
    df["skills"] = df["skills"].fillna("")
    return df
