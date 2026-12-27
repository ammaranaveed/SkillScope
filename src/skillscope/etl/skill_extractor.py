"""Find known skills inside free text such as job descriptions."""

from __future__ import annotations

import re
from typing import Iterable

from skillscope.etl.skills import SKILL_ALIASES

# Skills that are also everyday words or single letters. Searching for them in free
# text would create many false matches, so they are skipped (a documented limitation).
EXCLUDED_SKILLS = {"c", "go", "word", "flow", "sheets", "apl", "shell", "spring", "express"}

# Real skills that are also normal English words: counted only when capitalised ("Excel", "Spark").
CAPITALIZED_ONLY = {"excel", "spark", "swift", "ruby", "julia"}

# A skill must not touch a letter, digit, '+' or '#' ("mysql" is not "sql", "java" is not "javascript").
_LEFT = r"(?<![\w+#.])"
_RIGHT = r"(?![\w+#])"

# "R" only as a standalone capital letter, and not in "R&D".
_R_PATTERN = re.compile(r"(?<![\w+#.])R(?![\w+#&])")


def _compile(words: list[str], flags: int = 0) -> re.Pattern[str] | None:
    if not words:
        return None
    alternatives = "|".join(re.escape(word) for word in words)
    return re.compile(f"{_LEFT}({alternatives}){_RIGHT}", flags)


class SkillExtractor:
    """Finds the skills from a given vocabulary inside a text.

    Uses regular expressions to match known skills while reducing
    false positives through boundary and capitalization rules.
    Recognized aliases are mapped to canonical skill names.

    Extraction is vocabulary-based and does not infer skills
    that are not explicitly matched in the input text.
    """
    def __init__(self, vocabulary: Iterable[str]) -> None:
        vocab = {skill.strip().lower() for skill in vocabulary if skill and skill.strip()}
        # An alias spelling ("powerbi") is searched for and reported as its main spelling
        # ("power bi"), as long as the main spelling is part of the vocabulary.
        self._aliases = {a: main for a, main in SKILL_ALIASES.items() if main in vocab}
        searchable = vocab | set(self._aliases)

        # Longest first, so "sql server" wins over "sql".
        plain = sorted(
            searchable - EXCLUDED_SKILLS - CAPITALIZED_ONLY - {"r"}, key=len, reverse=True
        )
        capitalized = sorted(vocab & CAPITALIZED_ONLY, key=len, reverse=True)

        self._plain = _compile(plain, re.IGNORECASE)
        self._capitalized_forms = {word.capitalize(): word for word in capitalized}
        self._capitalized = _compile(list(self._capitalized_forms))
        self._has_r = "r" in vocab

    def extract(self, text: str | None) -> list[str]:
        """Return the unique skills found, in order of first appearance."""
        if not text:
            return []

        found: list[tuple[int, str]] = []
        if self._plain:
            found += [(m.start(), m.group(1).lower()) for m in self._plain.finditer(text)]
        if self._capitalized:
            found += [
                (m.start(), self._capitalized_forms[m.group(1)])
                for m in self._capitalized.finditer(text)
            ]
        if self._has_r:
            found += [(m.start(), "r") for m in _R_PATTERN.finditer(text)]

        found.sort()
        seen: set[str] = set()
        skills: list[str] = []
        for _, skill in found:
            skill = self._aliases.get(skill, skill)
            if skill not in seen:
                seen.add(skill)
                skills.append(skill)
        return skills
