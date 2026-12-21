"""Fines for late returns."""

from __future__ import annotations

from datetime import date

from library.loans import Loan
from library.opening import OpeningCalendar

DAILY_FINE_CENTS = {"book": 10, "dvd": 25, "magazine": 5}
FINE_CAP_CENTS = 300


def open_days_late(loan: Loan, returned: date, calendar: OpeningCalendar) -> int:
    """Open days after the due date, up to and including the return day."""
    return calendar.open_days_between(loan.due, returned)


def fine_cents(loan: Loan, returned: date, calendar: OpeningCalendar) -> int:
    """The fine for returning `loan` on `returned`: a daily rate per open day late, capped."""
    days = open_days_late(loan, returned, calendar)
    return min(days * DAILY_FINE_CENTS[loan.item.media], FINE_CAP_CENTS)
