"""Rule-based ('weak') labels for live job titles.

These labels come from keyword rules written by us, NOT from a model and NOT from
manual checking. They are an approximation and are reported as such.
The rules are checked against the 2023 dataset (training period only) with
scripts/validate_weak_labels.py, never tuned on the live data or the test period.
"""

from __future__ import annotations

import re

RULES_VERSION = "v2"

# Non-engineering roles get no family, even when the title mentions data or AI.
_EXCLUDE = re.compile(
    r"\b(?:product (?:manager|owner)|account (?:executive|manager)"
    r"|sales (?:manager|director|representative|executive))\b",
    re.IGNORECASE,
)

# Order matters: the FIRST matching rule wins ("Machine Learning Data Scientist" -> ML Engineer).
_RULE_PATTERNS = [
    ("Machine Learning Engineer",
     r"\b(machine learning|ml engineer|mlops|ai engineer|deep learning)\b"),
    ("Data Scientist",
     r"\bdata scien|\bdatenwissenschaft"),
    ("Data Engineer",
     r"\bdata engineer|\banalytics engineer|\bdataops|\bbig data|\betl\b"
     r"|\bdata platform (?:engineer|developer)|\bdata pipeline|\bdateningenieur"),
    ("Data Analyst",
     r"\bdata analy|\bdatenanaly|\bbi analyst|\bbi developer|\bbusiness intelligence"
     r"|\breporting analyst"),
    ("Business Analyst",
     r"\bbusiness analy|\bgesch(?:ä|ae)ftsanaly"),
    ("Cloud Engineer",
     r"\bcloud (?:engineer|architect|developer)|\bdevops\b|\bsre\b|\bsite reliability"
     r"|\bplatform engineer|\binfrastructure engineer"),
    ("Software Engineer",
     r"\bsoftware (?:engineer|developer|entwickler|ingenieur)|\bsoftwareentwickl"
     r"|\b(?:backend|back-end|frontend|front-end|full[- ]?stack)\b|\bsoftware development"),
]

RULES = [(family, re.compile(pattern, re.IGNORECASE)) for family, pattern in _RULE_PATTERNS]


def weak_label(title: str | None) -> str | None:
    """Return the role family a title points to, or None if no rule matches."""
    if not title or _EXCLUDE.search(title):
        return None
    for family, pattern in RULES:
        if pattern.search(title):
            return family
    return None