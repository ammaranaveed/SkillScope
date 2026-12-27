"""Tests for the skills parser."""

from skillscope.etl.skills import parse_skill_list


def test_parses_and_cleans_a_normal_list():
    assert parse_skill_list("['Python', ' SQL ']") == ["python", "sql"]


def test_removes_duplicates_and_keeps_order():
    assert parse_skill_list("['mongodb', 'mongodb', 'python']") == ["mongodb", "python"]


def test_missing_values_give_empty_list():
    assert parse_skill_list(None) == []
    assert parse_skill_list(float("nan")) == []
    assert parse_skill_list("") == []
    assert parse_skill_list("   ") == []


def test_malformed_text_does_not_crash():
    # Invalid Python literals should return an empty list
    # rather than interrupting the data cleaning process.
    assert parse_skill_list("not a list") == []
    assert parse_skill_list("['unclosed") == []

def test_non_list_value_gives_empty_list():
    assert parse_skill_list("123") == []
