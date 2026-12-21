"""grep-style search over a block of log text."""

import re

from logscan.context import context_groups

SEPARATOR = "--"


def find_hits(lines, pattern, ignore_case=False):
    """Return the indexes of the lines that match the regex `pattern`."""
    flags = re.IGNORECASE if ignore_case else 0
    rx = re.compile(pattern, flags)
    return [i for i, line in enumerate(lines) if rx.search(line)]


def search(text, pattern, before=0, after=0, ignore_case=False):
    """Return grep-style output lines for `pattern` in `text`.

    Every matching line is printed as "N:line" and every context line as
    "N-line", where N is the 1-based line number. Groups of lines that are
    not contiguous are separated by a "--" line.
    """
    lines = text.splitlines()
    hits = find_hits(lines, pattern, ignore_case)
    hit_set = set(hits)
    out = []
    for start, stop in context_groups(len(lines), hits, before, after):
        if out:
            out.append(SEPARATOR)
        for i in range(start, stop):
            mark = ":" if i in hit_set else "-"
            out.append(f"{i + 1}{mark}{lines[i]}")
    return out
