"""Helpers for the 'job_skills' column."""

from __future__ import annotations

import ast
from typing import Any


def parse_skill_list(value: Any) -> list[str]:
    """Convert one raw job_skills cell into a clean list of skills.

    In the CSV, skills are stored as text such as "['python', 'sql']".
    Missing cells arrive as NaN (a float) or None. Anything we cannot
    understand returns an empty list instead of crashing the whole run.
    """
    # NaN, None and pd.NA are not strings, so they all end up here.
    if not isinstance(value, str):
        return []

    text = value.strip()
    if not text:
        return []

    try:
        # literal_eval is the safe way to read a Python literal from text
        # (unlike eval, it cannot run arbitrary code).
        parsed = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return []

    if not isinstance(parsed, (list, tuple)):
        return []

    seen: set[str] = set()
    skills: list[str] = []
    for item in parsed:
        if not isinstance(item, str):
            continue
        skill = item.strip().lower()
        if skill and skill not in seen:  # drop duplicates, keep original order
            seen.add(skill)
            skills.append(skill)
    return skills