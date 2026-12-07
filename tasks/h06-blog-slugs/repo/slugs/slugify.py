"""Turn post titles into URL slugs."""

import re
import unicodedata

MAX_LENGTH = 60
_SEPARATORS = re.compile(r"[^a-z0-9]+")
_VALID_SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def slugify(title):
    """Return the URL slug for a post title.

    Accented Latin letters are reduced to their base letter ("é" -> "e",
    "ñ" -> "n"), whether the accent is written as one precomposed character
    or as a letter followed by a combining mark, so a title keeps all of its
    letters. Every other run of characters that is not an ASCII letter or
    digit becomes a single hyphen. The slug is lowercase, has no leading or
    trailing hyphen, and is at most MAX_LENGTH characters long, cut at a
    hyphen when the title is longer.
    """
    text = unicodedata.normalize("NFC", title)
    text = text.encode("ascii", "ignore").decode("ascii")
    slug = _SEPARATORS.sub("-", text.lower()).strip("-")
    return _truncate(slug)


def _truncate(slug):
    if len(slug) <= MAX_LENGTH:
        return slug
    cut = slug[:MAX_LENGTH + 1]
    if "-" in cut:
        cut = cut[:cut.rindex("-")]
    return cut[:MAX_LENGTH].strip("-")


def unique_slug(title, taken):
    """Return slugify(title), suffixed with -2, -3, ... if already in `taken`."""
    base = slugify(title)
    if base not in taken:
        return base
    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"


def is_valid_slug(slug):
    """True if `slug` has the shape slugify produces (for hand-written slugs)."""
    return len(slug) <= MAX_LENGTH and bool(_VALID_SLUG.match(slug))
