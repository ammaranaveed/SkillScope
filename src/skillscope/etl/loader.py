"""Load the raw historical job dataset."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from skillscope.config import RAW_CSV

EXPECTED_COLUMNS = [
    "job_title_short",
    "job_title",
    "job_location",
    "job_via",
    "job_schedule_type",
    "job_work_from_home",
    "search_location",
    "job_posted_date",
    "job_no_degree_mention",
    "job_health_insurance",
    "job_country",
    "salary_rate",
    "salary_year_avg",
    "salary_hour_avg",
    "company_name",
    "job_skills",
    "job_type_skills",
]


def load_raw_jobs(path: Path = RAW_CSV, nrows: int | None = None) -> pd.DataFrame:
        """Read the raw CSV, check its columns and parse the posting date.

    Args:
        path: CSV file to read (defaults to the full dataset).
        nrows: read only the first N rows (handy for quick experiments).

    Raises:
        FileNotFoundError: If the dataset file does not exist.
        ValueError: If required dataset columns are missing.

    Invalid posting dates are converted to NaT for subsequent cleaning.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run: python scripts/download_data.py"
        )

    df = pd.read_csv(path, nrows=nrows)

    missing = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing expected columns: {missing}")

    # errors="coerce" turns unreadable dates into NaT instead of crashing.
    df["job_posted_date"] = pd.to_datetime(df["job_posted_date"], errors="coerce")
    return df
