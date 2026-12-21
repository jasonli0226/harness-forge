"""ISBN check-digit rules."""

import re

ISBN10_LENGTH = 10
ISBN13_LENGTH = 13
TEN = "X"  # an ISBN-10 check digit of 10 is written as X
LABEL_CHARS = "ISBN-103: "


def _strip_label(raw):
    """Remove a leading "ISBN", "ISBN-10" or "ISBN-13" label, with its colon."""
    return raw.lstrip(LABEL_CHARS)


def normalize(raw):
    """Return the bare code: label, hyphens and spaces removed, letters upper-cased.

    Any other character is kept, so it makes the code invalid.
    """
    code = _strip_label(raw.strip().upper())
    return re.sub(r"[ -]", "", code)


def _isbn10_check(first9):
    total = sum((10 - i) * int(d) for i, d in enumerate(first9))
    check = (11 - total % 11) % 11
    return TEN if check == 10 else str(check)


def _isbn13_check(first12):
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(first12))
    return str((10 - total % 10) % 10)


def is_valid_isbn10(raw):
    """True for a valid ISBN-10. The check digit may be X (or x) for 10."""
    code = normalize(raw)
    if len(code) != ISBN10_LENGTH or not code[:9].isdigit():
        return False
    return code[9] == _isbn10_check(code[:9])


def is_valid_isbn13(raw):
    code = normalize(raw)
    if len(code) != ISBN13_LENGTH or not code.isdigit():
        return False
    return code[12] == _isbn13_check(code[:12])


def is_valid(raw):
    return is_valid_isbn10(raw) or is_valid_isbn13(raw)


def to_isbn13(raw):
    """Convert a valid ISBN-10 to the bare ISBN-13 with the 978 prefix."""
    if not is_valid_isbn10(raw):
        raise ValueError(f"not a valid ISBN-10: {raw!r}")
    first12 = "978" + normalize(raw)[:9]
    return first12 + _isbn13_check(first12)


def to_isbn10(raw):
    """Convert a valid 978-prefixed ISBN-13 to the bare ISBN-10."""
    if not is_valid_isbn13(raw):
        raise ValueError(f"not a valid ISBN-13: {raw!r}")
    code = normalize(raw)
    if not code.startswith("978"):
        raise ValueError(f"only 978 codes have an ISBN-10 form: {raw!r}")
    return code[3:12] + _isbn10_check(code[3:12])
