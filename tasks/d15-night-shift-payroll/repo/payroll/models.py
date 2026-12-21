"""Core records of a payroll run."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class Employee:
    """Someone on the payroll, with an hourly base rate in cents."""

    code: str
    name: str
    rate_cents: int


@dataclass(frozen=True)
class Shift:
    """One worked shift.

    `start` and `end` are the moments the shift began and ended, and `end` is
    always after `start`. The workday of a shift is the calendar date on which
    it starts, which is the date written on its timesheet line, even when the
    shift runs past midnight.
    """

    employee: str
    start: datetime
    end: datetime
    break_minutes: int = 0

    @property
    def workday(self) -> date:
        return self.start.date()

    @property
    def minutes(self) -> int:
        """Paid minutes: the length of the shift minus its unpaid break."""
        length = int((self.end - self.start).total_seconds() // 60)
        return length - self.break_minutes


@dataclass(frozen=True)
class Payslip:
    """Pay for one employee over a timesheet.

    Minutes are split three ways: regular, overtime and holiday. Holiday
    minutes are never also counted as regular or overtime.
    """

    employee: Employee
    regular_minutes: int
    overtime_minutes: int
    holiday_minutes: int
    gross_cents: int
    workdays: tuple[date, ...] = field(default=())

    @property
    def total_minutes(self) -> int:
        return self.regular_minutes + self.overtime_minutes + self.holiday_minutes
