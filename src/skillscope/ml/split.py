"""Time-based train/test split."""

from __future__ import annotations

import pandas as pd

from skillscope.config import TEST_START_DATE


def time_split(
    df: pd.DataFrame,
    date_column: str = "job_posted_date",
    test_start: str = TEST_START_DATE,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split by date: rows before `test_start` train, rows from it onwards test.

    A random split would mix months together. A time split behaves like real
    life: the model learns from the past and is judged on the future.
    """
    cutoff = pd.Timestamp(test_start)
    is_test = df[date_column] >= cutoff

    train = df.loc[~is_test].copy()
    test = df.loc[is_test].copy()

    if train.empty or test.empty:
        raise ValueError(
            f"Split at {test_start} left an empty side: "
            f"{len(train)} train rows, {len(test)} test rows."
        )
    return train, test