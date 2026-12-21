"""Splitting text into index tokens."""

import re

_WORD = re.compile(r"[^\W_]+")


def tokenize(text):
    """Return the lowercase word tokens of `text`, in order.

    A token is a maximal run of letters and digits; everything else
    (spaces, punctuation, hyphens, underscores) separates tokens.
    """
    return [word.lower() for word in _WORD.findall(text)]
