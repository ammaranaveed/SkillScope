"""Tests for the 2023 summary (a tiny hand-made table)."""

import pandas as pd
import pytest

from skillscope.etl.summary import build_historical_summary


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "job_title_short": ["Data Analyst", "Senior Data Analyst", "Data Engineer", "Data Engineer"],
            "job_posted_date": pd.to_datetime(["2023-01-05", "2023-01-20", "2023-02-03", "2023-02-10"]),
            "posted_month": ["2023-01", "2023-01", "2023-02", "2023-02"],
            "job_work_from_home": [False, True, False, False],
            "skills": ["sql|python", "sql|powerbi", "python|spark", ""],
            "has_skills": [True, True, True, False],
        }
    )


def test_totals_and_class_counts():
    summary = build_historical_summary(_frame())
    assert summary["totals"]["rows"] == 4
    assert summary["totals"]["rows_with_skills"] == 3
    assert summary["totals"]["remote_share"] == 0.25
    assert {c["label"]: c["count"] for c in summary["class_counts"]}["Data Engineer"] == 2
    # 'Senior Data Analyst' is merged into its family
    assert {c["label"]: c["count"] for c in summary["family_counts"]} == {
        "Data Analyst": 2, "Data Engineer": 2,
    }
    assert [m["count"] for m in summary["monthly_postings"]] == [2, 2]


def test_top_skills_pairs_and_aliases():
    summary = build_historical_summary(_frame())
    counts = {s["skill"]: s["count"] for s in summary["top_skills"]}
    assert counts == {"sql": 2, "python": 2, "power bi": 1, "spark": 1}  # 'powerbi' became 'power bi'
    sql = next(s for s in summary["top_skills"] if s["skill"] == "sql")
    # Share is based on postings with skills.
    assert sql["share"] == pytest.approx(2 / 3, abs=1e-3)
    pairs = {tuple(p["pair"]): p["count"] for p in summary["top_pairs"]}
    assert pairs[("python", "sql")] == 1
    assert pairs[("power bi", "sql")] == 1


def test_family_heatmap_and_monthly_trend():
    summary = build_historical_summary(_frame())
    share = summary["by_family"]["share"]
    assert share["Data Analyst"]["sql"] == 1.0
    assert share["Data Analyst"]["python"] == 0.5
    assert share["Data Engineer"]["spark"] == 1.0
    assert share["Data Engineer"]["sql"] == 0.0
    sql_trend = {p["month"]: p["share"] for p in summary["monthly_skill_share"]["sql"]}
    assert sql_trend == {"2023-01": 1.0, "2023-02": 0.0}


def test_empty_table_is_rejected():
    with pytest.raises(ValueError):
        build_historical_summary(_frame().iloc[0:0])
