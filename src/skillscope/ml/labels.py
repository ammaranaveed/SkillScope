"""Label helpers."""

from __future__ import annotations

import pandas as pd


def to_family(labels: pd.Series) -> pd.Series:
    """Merge 'Senior X' into 'X': 10 classes become 7 role families.

    Skills alone can hardly tell a Data Scientist from a Senior Data Scientist,
    so we also test a version of the task without the seniority level.
    """
    return labels.str.replace(r"^Senior\s+", "", regex=True)