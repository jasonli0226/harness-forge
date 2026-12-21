"""Helpers for scanning a page bitmap.

A bitmap is a sequence of booleans, one per page: True means the page is in
use, False means it is free.
"""


def free_runs(bitmap):
    """Return the maximal runs of free pages as (start, length) tuples.

    Runs are listed in ascending order of start. Every free page belongs to
    exactly one run, and a run's length counts all of its pages.
    """
    runs = []
    start = None
    for index, used in enumerate(bitmap):
        if not used and start is None:
            start = index
        elif used and start is not None:
            runs.append((start, index - start))
            start = None
    if start is not None:
        last = len(bitmap) - 1
        runs.append((start, last - start))
    return runs


def used_count(bitmap):
    """Return how many pages are in use."""
    return sum(1 for used in bitmap if used)
