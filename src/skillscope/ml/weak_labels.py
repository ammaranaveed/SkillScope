"""Rule-based ('weak') labels for live job titles.

These labels come from keyword rules written by us, NOT from a model and NOT from
manual checking. They are an approximation and are reported as such.

The rules try to copy the labelling convention of the 2023 dataset. They are checked
against its training period (Jan-Sep 2023) with scripts/validate_weak_labels.py and are
never tuned on the live data or on the Oct-Dec test period.

v3 changes (from the disagreement analysis of v2):
- BI / reporting analysts count as Business Analysts, like the dataset does.
- "Data Scientist" in a title beats "machine learning".
- "Data Science Engineer" is a Data Engineer.
- DevOps is no longer labelled Cloud Engineer (the dataset calls those Software Engineers,
  so they are left unlabelled).
"""

from __future__ import annotations

import re

RULES_VERSION = "v3"

# Non-engineering roles get no family, even when the title mentions data or AI.
_EXCLUDE = re.compile(
    r"\b(?:product (?:manager|owner)|account (?:executive|manager)"
    r"|sales (?:manager|director|representative|executive))\b",
    re.IGNORECASE,
)

# Order matters: the FIRST matching rule wins.
_RULE_PATTERNS = [
    ("Data Scientist",
     # "data science engineer" is a Data Engineer, so it is blocked here.
     r"\bdata scien(?:ce|tist)s?\b(?!\s+engineer)|\bdatenwissenschaft"),
    ("Data Engineer",
     r"\bdata engineer|\bdata science engineer|\banalytics engineer|\bdataops|\bbig data"
     r"|\betl\b|\bdata platform (?:engineer|developer)|\bdata pipeline|\bdateningenieur"),
    ("Business Analyst",
     r"\bbusiness analy|\bbusiness intelligence analy|\bbi analyst|\breporting analyst"
     r"|\bgesch(?:ä|ae)ftsanaly"),
    ("Data Analyst",
     r"\bdata analy|\bdatenanaly|\bbi developer|\bbusiness intelligence"),
    ("Machine Learning Engineer",
     r"\b(machine learning|ml engineer|mlops|ai engineer|deep learning)\b"),
    ("Cloud Engineer",
     r"\bcloud (?:engineer|architect|developer)|\bsre\b|\bsite reliability"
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