"""Reminder and overdue notices."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from library.loans import Loan
from library.opening import OpeningCalendar


@dataclass(frozen=True)
class Notice:
    card: str
    barcode: str
    kind: str  # "due-soon" or "overdue"


def notices_for(loans: Iterable[Loan], today: date, calendar: OpeningCalendar) -> list[Notice]:
    """Notices to send on `today` for loans that are still out.

    A "due-soon" notice goes out on the last open day before the due date.
    An "overdue" notice goes out on the first open day after the due date.
    """
    notices = []
    for loan in loans:
        if loan.returned is not None:
            continue
        if today == calendar.previous_open_day(loan.due):
            notices.append(Notice(loan.member.card, loan.item.barcode, "due-soon"))
        elif today == calendar.next_open_day(loan.due):
            notices.append(Notice(loan.member.card, loan.item.barcode, "overdue"))
    return notices
