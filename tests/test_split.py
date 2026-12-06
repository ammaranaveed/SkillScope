"""Tests for the time-based split."""

import pandas as pd
import pytest

from skillscope.ml.split import time_split


def _frame(dates):
    # format="ISO8601" lets pandas accept dates both with and without a time part.
    parsed = pd.to_datetime(dates, format="ISO8601")
    return pd.DataFrame({"job_posted_date": parsed, "x": range(len(dates))})


def test_split_uses_cutoff_date():
    df = _frame(["2023-09-30 23:59:59", "2023-10-01 00:00:00", "2023-12-31"])
    train, test = time_split(df, test_start="2023-10-01")
    assert train["x"].tolist() == [0]
    assert test["x"].tolist() == [1, 2]


def test_split_keeps_every_row_exactly_once():
    df = _frame(["2023-01-05", "2023-06-15", "2023-10-02", "2023-11-20", "2023-12-01"])
    train, test = time_split(df, test_start="2023-10-01")
    assert len(train) + len(test) == len(df)
    assert set(train.index).isdisjoint(test.index)


def test_split_fails_if_one_side_is_empty():
    df = _frame(["2023-01-05", "2023-02-10"])
    with pytest.raises(ValueError):
        time_split(df, test_start="2023-10-01")