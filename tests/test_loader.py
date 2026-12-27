"""Tests for the dataset loader (uses the small committed sample)."""

import pandas as pd
import pytest

from skillscope.config import SAMPLE_CSV
from skillscope.etl.loader import EXPECTED_COLUMNS, load_raw_jobs


def test_sample_loads_with_expected_columns():
    df = load_raw_jobs(SAMPLE_CSV)
    # Verify the committed sample size and required dataset columns.
    assert len(df) == 2000
    for column in EXPECTED_COLUMNS:
        assert column in df.columns


def test_posting_date_is_parsed_as_datetime():
    df = load_raw_jobs(SAMPLE_CSV)
    assert pd.api.types.is_datetime64_any_dtype(df["job_posted_date"])


def test_missing_file_gives_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_raw_jobs(tmp_path / "does_not_exist.csv")
