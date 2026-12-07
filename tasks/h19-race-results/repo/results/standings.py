"""Ranking finishers."""

from typing import NamedTuple

from results.timefmt import format_gap, format_time


class Finisher(NamedTuple):
    bib: int
    name: str
    seconds: float


def standings(finishers):
    """Return result rows (place, name, time, gap) ordered by finish time.

    Runners with equal raw times share a place. The leader's gap is "".
    Ties in time are listed by bib number.
    """
    ordered = sorted(finishers, key=lambda f: (f.seconds, f.bib))
    rows = []
    leader = ordered[0].seconds if ordered else 0.0
    place = 0
    previous = None
    for index, runner in enumerate(ordered, start=1):
        if runner.seconds != previous:
            place = index
            previous = runner.seconds
        gap = format_gap(runner.seconds - leader) if place > 1 else ""
        rows.append((place, runner.name, format_time(runner.seconds), gap))
    return rows
