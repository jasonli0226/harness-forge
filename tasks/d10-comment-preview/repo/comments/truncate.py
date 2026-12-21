"""Shortening text for previews."""

from __future__ import annotations

ELLIPSIS = "…"


def collapse_whitespace(text: str) -> str:
    """Turn runs of whitespace (including newlines) into single spaces."""
    return " ".join(text.split())


def truncate(text: str, limit: int) -> str:
    """Shorten `text` to at most `limit` characters, ending in an ellipsis if cut.

    Trailing spaces before the ellipsis are dropped.
    """
    if limit < 1:
        raise ValueError("limit must be positive")
    if len(text) <= limit:
        return text
    return text[:limit - len(ELLIPSIS)].rstrip() + ELLIPSIS
