"""Parse timesheet exports into shifts."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from payroll.clock import ClockError, overlaps, parse_clock, shift_window
from payroll.models import Shift

FIELDS = ("employee", "date", "start", "end", "break")
MAX_BREAK_MINUTES = 120


class TimesheetError(ValueError):
    """A timesheet line is malformed; the message names the line number."""


def _parse_line(number: int, line: str) -> Shift:
    parts = [p.strip() for p in line.split(",")]
    if len(parts) == len(FIELDS) - 1:
        parts.append("0")
    if len(parts) != len(FIELDS):
        raise TimesheetError(f"line {number}: expected {len(FIELDS)} fields, got {len(parts)}")
    employee, day_text, start_text, end_text, break_text = parts
    if not employee:
        raise TimesheetError(f"line {number}: missing employee code")
    try:
        day = date.fromisoformat(day_text)
    except ValueError:
        raise TimesheetError(f"line {number}: bad date {day_text!r}") from None
    try:
        start, end = parse_clock(start_text), parse_clock(end_text)
    except ClockError as exc:
        raise TimesheetError(f"line {number}: {exc}") from None
    if not break_text.isdigit() or int(break_text) > MAX_BREAK_MINUTES:
        raise TimesheetError(f"line {number}: bad break {break_text!r}")
    begin, finish = shift_window(day, start, end)
    shift = Shift(employee, begin, finish, int(break_text))
    if shift.minutes <= 0:
        raise TimesheetError(f"line {number}: break is longer than the shift")
    return shift


def parse_timesheet(text: str) -> list[Shift]:
    """Shifts from a CSV-like export, one "employee,date,start,end[,break]" per line.

    Blank lines and lines starting with "#" are skipped. A shift that ends at
    or before its start time runs past midnight. Two shifts of the same
    employee may not overlap.
    """
    shifts = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        shifts.append((number, _parse_line(number, line)))
    _reject_overlaps(shifts)
    return [shift for _, shift in shifts]


def _reject_overlaps(numbered: list[tuple[int, Shift]]) -> None:
    by_employee: dict[str, list[tuple[int, Shift]]] = defaultdict(list)
    for number, shift in numbered:
        by_employee[shift.employee].append((number, shift))
    for entries in by_employee.values():
        entries.sort(key=lambda e: e[1].start)
        for (n1, s1), (n2, s2) in zip(entries, entries[1:]):
            if overlaps((s1.start, s1.end), (s2.start, s2.end)):
                raise TimesheetError(f"line {n2}: overlaps the shift on line {n1}")
