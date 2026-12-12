"""Small helpers shared by several services."""

from __future__ import annotations

from functools import lru_cache
from typing import Iterable

from skillscope.ml.weak_labels import RULES, weak_label

SOURCE_INFO = {
    "arbeitnow": {"name": "Arbeitnow", "url": "https://www.arbeitnow.com"},
    "remotive": {"name": "Remotive", "url": "https://remotive.com"},
}

# The 7 role families the weak-label rules know.
FAMILIES = sorted(family for family, _ in RULES)


@lru_cache(maxsize=100_000)
def role_family(title: str) -> str | None:
    """Role family a title points to (cached: the same titles come back again and again)."""
    return weak_label(title)


def source_name(source: str) -> str:
    return SOURCE_INFO.get(source, {}).get("name", source)


def split_skills(text: str | None) -> list[str]:
    """'python|sql' -> ['python', 'sql']."""
    return [skill for skill in (text or "").split("|") if skill]


def attribution(sources: Iterable[str]) -> list[dict[str, str]]:
    """Source credits to show next to listings (Arbeitnow and Remotive ask for them)."""
    return [
        {"source": name, "name": source_name(name), "url": SOURCE_INFO.get(name, {}).get("url", "")}
        for name in sorted(set(sources))
    ]