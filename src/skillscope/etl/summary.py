"""Aggregate numbers about the historical dataset for the dashboard.

Only aggregate statistics are returned, not individual job records.
Overall skill and skill-pair shares use postings with available skills
as the denominator. Family and monthly skill shares use the corresponding
family or monthly subset of those postings.
Skill shares may sum to more than 100 percent because a posting
can contain multiple skills.
"""

from __future__ import annotations

from collections import Counter
from itertools import combinations

import pandas as pd

from skillscope.etl.clean import SKILL_SEPARATOR
from skillscope.etl.skills import canonicalize_skill_text
from skillscope.ml.labels import to_family

TOP_SKILLS = 30
HEATMAP_SKILLS = 12
TREND_SKILLS = 6
TOP_PAIRS = 15


def _counts_table(series: pd.Series) -> list[dict]:
    counts = series.value_counts()
    total = float(counts.sum())
    return [
        {"label": str(label), "count": int(n), "share": round(float(n) / total, 4)}
        for label, n in counts.items()
    ]


def build_historical_summary(df: pd.DataFrame) -> dict:
    """Summarise the cleaned dataset (output of etl/clean.py) into plain numbers."""
    if df.empty:
        raise ValueError("Cannot summarise an empty table")

    usable = df[df["has_skills"]].copy()
    n_usable = len(usable)

    monthly = df.groupby("posted_month").size().sort_index()
    summary: dict = {
        "schema_version": 1,
        "source": "Luke Barousse Data Jobs (Hugging Face), Apache-2.0",
        "period": {
            "start": str(df["job_posted_date"].min().date()),
            "end": str(df["job_posted_date"].max().date()),
        },
        "totals": {
            "rows": int(len(df)),
            "rows_with_skills": int(n_usable),
            "share_with_skills": round(n_usable / len(df), 4),
            "remote_share": round(float(df["job_work_from_home"].astype(bool).mean()), 4),
        },
        "class_counts": _counts_table(df["job_title_short"]),
        "family_counts": _counts_table(to_family(df["job_title_short"])),
        "monthly_postings": [{"month": str(m), "count": int(n)} for m, n in monthly.items()],
        "top_skills": [],
        "top_pairs": [],
        "by_family": {"skills": [], "families": [], "family_sizes": {}, "share": {}},
        "monthly_skill_share": {},
    }
    if n_usable == 0:
        return summary

    # Same skill spelling everywhere (for example 'powerbi' -> 'power bi').
    usable["skills"] = usable["skills"].map(canonicalize_skill_text)
    usable["family"] = to_family(usable["job_title_short"])

    # One row per (posting, skill).
    skill_rows = usable[["posted_month", "family"]].copy()
    skill_rows["skill"] = usable["skills"].str.split(SKILL_SEPARATOR)
    skill_rows = skill_rows.explode("skill")
    skill_rows = skill_rows[skill_rows["skill"].notna() & (skill_rows["skill"] != "")]

    top = skill_rows["skill"].value_counts()
    summary["top_skills"] = [
        {"skill": str(s), "count": int(n), "share": round(float(n) / n_usable, 4)}
        for s, n in top.head(TOP_SKILLS).items()
    ]

    # Skills that are often listed together.
    pair_counter: Counter = Counter()
    for text in usable["skills"]:
        pair_counter.update(combinations(sorted(set(text.split(SKILL_SEPARATOR))), 2))
    summary["top_pairs"] = [
        {"pair": [a, b], "count": int(n), "share": round(n / n_usable, 4)}
        for (a, b), n in pair_counter.most_common(TOP_PAIRS)
    ]

    # Heatmap: for each role family, the share of its postings that list each top skill.
    family_sizes = usable["family"].value_counts()
    heat_skills = [str(s) for s in top.head(HEATMAP_SKILLS).index]
    counts = (
        skill_rows[skill_rows["skill"].isin(heat_skills)]
        .groupby(["family", "skill"]).size().unstack(fill_value=0)
        .reindex(index=family_sizes.index, columns=heat_skills, fill_value=0)
    )
    summary["by_family"] = {
        "skills": heat_skills,
        "families": [str(f) for f in family_sizes.index],
        "family_sizes": {str(f): int(n) for f, n in family_sizes.items()},
        "share": {
            str(f): {s: round(float(counts.loc[f, s]) / float(family_sizes[f]), 4) for s in heat_skills}
            for f in family_sizes.index
        },
    }

    # 2023 month-by-month share of postings that list each of the top skills.
    month_sizes = usable.groupby("posted_month").size()
    trend_skills = [str(s) for s in top.head(TREND_SKILLS).index]
    monthly_counts = (
        skill_rows[skill_rows["skill"].isin(trend_skills)]
        .groupby(["posted_month", "skill"]).size().unstack(fill_value=0)
        .reindex(index=month_sizes.index, columns=trend_skills, fill_value=0)
    )
    summary["monthly_skill_share"] = {
        s: [
            {"month": str(m), "share": round(float(monthly_counts.loc[m, s]) / float(month_sizes[m]), 4)}
            for m in month_sizes.index
        ]
        for s in trend_skills
    }
    return summary
