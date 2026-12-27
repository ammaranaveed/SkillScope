"""Helpers for the 'job_skills' column and for skill-name normalisation.

Parsing handles lowercase conversion and duplicate removal.
Canonicalisation handles known alternative skill spellings.
"""

from __future__ import annotations

import ast
from typing import Any

# Different spellings of the same skill. Key = the rarer spelling, value = the spelling the
# models learned from most. Used on live data, on typed input and in drift reports.
SKILL_ALIASES = {"powerbi": "power bi"}


def canonical_skill(skill: str) -> str:
    """Map an alias spelling to its main spelling ('powerbi' -> 'power bi')."""
    return SKILL_ALIASES.get(skill, skill)


def canonicalize_skill_text(text: str, separator: str = "|") -> str:
    """Apply canonical_skill to 'a|b|c' text and drop duplicates, keeping the order."""
    seen: set[str] = set()
    result: list[str] = []
    for skill in text.split(separator) if text else []:
        skill = canonical_skill(skill.strip())
        if skill and skill not in seen:
            seen.add(skill)
            result.append(skill)
    return separator.join(result)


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
        if skill and skill not in seen:
            seen.add(skill)
            skills.append(skill)
    return skills
