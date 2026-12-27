"""Turn the HTML found in job descriptions into plain text.

Designed for text extraction and whitespace normalisation,
not for sanitising HTML for safe browser rendering.
"""

from __future__ import annotations

import html
import re

_BLOCK_TAGS = re.compile(r"</?(?:p|div|br|li|ul|ol|h[1-6]|tr|table)\b[^>]*>", re.IGNORECASE)
_ANY_TAG = re.compile(r"<[^>]+>")
_WHITESPACE = re.compile(r"\s+")


def html_to_text(raw: str | None) -> str:
    """Return readable plain text.

    Works for real HTML ("<p>Hi</p>") and for HTML that was sent as escaped text
    ("&lt;p&gt;Hi&lt;/p&gt;"), which is how the Arbeitnow API delivers it.
    """
    if not raw:
        return ""
    text = html.unescape(raw)              # "&lt;p&gt;" -> "<p>"
    text = _BLOCK_TAGS.sub(" ", text)      # block tags become spaces so words do not stick together
    text = _ANY_TAG.sub("", text)          # remove every other tag
    text = html.unescape(text)             # "&amp;nbsp;" -> "&nbsp;" -> a non-breaking space
    text = text.replace("\xa0", " ")
    return _WHITESPACE.sub(" ", text).strip()
