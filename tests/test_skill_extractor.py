"""Tests for finding skills in free text."""

import pytest

from skillscope.etl.skill_extractor import SkillExtractor

VOCAB = {
    "python", "sql", "sql server", "power bi", "excel", "spark", "r", "go", "c",
    "c++", "node.js", "aws", "java", "javascript", "word",
}


@pytest.fixture
def extractor():
    return SkillExtractor(VOCAB)


def test_multi_word_skills_and_order(extractor):
    text = "We use Python, SQL Server and Power BI."
    assert extractor.extract(text) == ["python", "sql server", "power bi"]


def test_java_is_not_javascript_and_duplicates_collapse(extractor):
    assert extractor.extract("Java and JavaScript") == ["java", "javascript"]
    assert extractor.extract("Python, python, PYTHON") == ["python"]


def test_r_after_a_slash_is_found(extractor):
    assert extractor.extract("PYTHON/R") == ["python", "r"]


def test_r_and_d_and_everyday_words_are_not_skills(extractor):
    assert extractor.extract("Our R&D team: we go to Word of mouth") == []


def test_capitalised_only_skills(extractor):
    # Distinguish skill names from ordinary words using capitalisation.
    text = "You will excel in this role. Excel and Spark are a plus; spark ideas."
    assert extractor.extract(text) == ["excel", "spark"]

def test_symbols_in_skill_names(extractor):
    assert extractor.extract("C++ and Node.js on AWS") == ["c++", "node.js", "aws"]


def test_a_skill_inside_another_word_is_ignored(extractor):
    assert extractor.extract("mysql is not sql") == ["sql"]


def test_empty_input(extractor):
    assert extractor.extract("") == []
    assert extractor.extract(None) == []
