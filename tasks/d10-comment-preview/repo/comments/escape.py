"""HTML escaping for user-written text."""

from __future__ import annotations

REPLACEMENTS = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#x27;",
}


def escape_html(text: str) -> str:
    """Escape text so it can be placed inside HTML element content or attributes."""
    return "".join(REPLACEMENTS.get(ch, ch) for ch in text)
