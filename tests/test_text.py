"""Tests for turning HTML into plain text."""

from skillscope.etl.text import html_to_text


def test_escaped_html_from_arbeitnow_becomes_plain_text():
    # Cover escaped HTML tags and double-encoded entities.
    raw = "&lt;p&gt;Python &amp;amp; SQL&lt;/p&gt;&lt;ul&gt;&lt;li&gt;AWS&lt;/li&gt;&lt;/ul&gt;"
    assert html_to_text(raw) == "Python & SQL AWS"


def test_real_html_also_works():
    assert html_to_text("<p>Hello <b>world</b></p><p>Bye</p>") == "Hello world Bye"


def test_non_breaking_spaces_and_whitespace_are_collapsed():
    assert html_to_text("A&amp;nbsp;B\n\n   C") == "A B C"


def test_empty_input():
    assert html_to_text(None) == ""
    assert html_to_text("") == ""
