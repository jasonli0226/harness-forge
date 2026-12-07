"""Normalizing phone numbers to E.164 ('+' followed by country code and number).

Accepted input:
- international numbers starting with '+' or '00' (e.g. +44 20 7946 0958)
- national numbers for the default country (e.g. (555) 123-4567)
"""

from __future__ import annotations

import re

DEFAULT_COUNTRY = "1"
NATIONAL_LENGTH = 10
INTERNATIONAL_PREFIX = "00"
MIN_E164_DIGITS = 8
MAX_E164_DIGITS = 15


class InvalidNumber(ValueError):
    pass


def _clean(raw: str) -> str:
    """Drop the punctuation people type between digits."""
    return re.sub(r"\D", "", raw)


def normalize(raw: str, country: str = DEFAULT_COUNTRY) -> str:
    """Return the number in E.164 form or raise InvalidNumber."""
    cleaned = _clean(raw.strip())
    if cleaned.startswith("+"):
        digits = cleaned[1:]
    elif cleaned.startswith(INTERNATIONAL_PREFIX):
        digits = cleaned[len(INTERNATIONAL_PREFIX):]
    elif len(cleaned) == NATIONAL_LENGTH:
        digits = country + cleaned
    elif len(cleaned) == NATIONAL_LENGTH + len(country) and cleaned.startswith(country):
        digits = cleaned
    else:
        raise InvalidNumber(f"cannot understand phone number {raw!r}")
    if not digits.isdigit() or not MIN_E164_DIGITS <= len(digits) <= MAX_E164_DIGITS:
        raise InvalidNumber(f"cannot understand phone number {raw!r}")
    return "+" + digits


def same_number(a: str, b: str, country: str = DEFAULT_COUNTRY) -> bool:
    """True when both strings are the same phone number."""
    return normalize(a, country) == normalize(b, country)


def format_display(number: str) -> str:
    """Readable form of a normalized number; NANP numbers get (555) 123-4567 style."""
    if number.startswith("+1") and len(number) == 12:
        area, prefix, line = number[2:5], number[5:8], number[8:]
        return f"+1 ({area}) {prefix}-{line}"
    return number
