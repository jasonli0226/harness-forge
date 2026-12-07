"""Turning raw value text into Python values."""

from __future__ import annotations

TRUE_WORDS = frozenset({"true", "yes", "on"})
FALSE_WORDS = frozenset({"false", "no", "off"})
QUOTES = ("'", '"')


def unquote(text: str) -> str | None:
    """Return the inside of a quoted string, or None if `text` is not quoted."""
    if len(text) >= 2 and text[0] in QUOTES and text[-1] == text[0]:
        return text[1:-1]
    return None


def coerce(text: str) -> str | int | float | bool:
    """Interpret a value: quoted text stays a string, otherwise try bool/int/float."""
    quoted = unquote(text)
    if quoted is not None:
        return quoted
    lowered = text.lower()
    if lowered in TRUE_WORDS:
        return True
    if lowered in FALSE_WORDS:
        return False
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text
