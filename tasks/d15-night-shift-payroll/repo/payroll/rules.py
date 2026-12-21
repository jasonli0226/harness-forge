"""Working-time rules: workday totals, overtime and holiday time."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from datetime import date

from payroll.holidays import HolidayCalendar
from payroll.models import Shift
from payroll.rates import REGULAR_MINUTES_PER_WORKDAY


def minutes_by_workday(shifts: Iterable[Shift]) -> dict[date, int]:
    """Paid minutes per workday, in date order."""
    totals: dict[date, int] = defaultdict(int)
    for shift in shifts:
        totals[shift.workday] += shift.minutes
    return dict(sorted(totals.items()))


def split_regular_overtime(per_day: dict[date, int]) -> tuple[int, int]:
    """Regular and overtime minutes over a set of workdays.

    On each workday, minutes beyond the regular allowance are overtime. Short
    days do not offset long ones.
    """
    regular = overtime = 0
    for minutes in per_day.values():
        regular += min(minutes, REGULAR_MINUTES_PER_WORKDAY)
        overtime += max(0, minutes - REGULAR_MINUTES_PER_WORKDAY)
    return regular, overtime


def holiday_minutes(shifts: Iterable[Shift], calendar: HolidayCalendar) -> int:
    """Minutes of the shifts whose workday is a holiday."""
    return sum(s.minutes for s in shifts if calendar.is_holiday(s.workday))


def working_shifts(shifts: Iterable[Shift], calendar: HolidayCalendar) -> list[Shift]:
    """The shifts whose workday is not a holiday."""
    return [s for s in shifts if not calendar.is_holiday(s.workday)]
