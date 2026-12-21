"""Lending and renewing items."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from library.catalog import Item
from library.members import Member, can_borrow
from library.opening import OpeningCalendar

MAX_RENEWALS = 2


class LoanError(ValueError):
    """A loan or renewal is not allowed."""


@dataclass(frozen=True)
class Loan:
    """An item lent to a member.

    `due` is the last open day on which the item can be returned without a
    fine. A loan of n open days that starts on day S is due on the n-th open
    day after S.
    """

    item: Item
    member: Member
    start: date
    due: date
    renewals: int = 0
    returned: date | None = None


def checkout(item: Item, member: Member, day: date, calendar: OpeningCalendar,
             current_loans: int = 0) -> Loan:
    """Lend `item` to `member` on open day `day`."""
    if not calendar.is_open(day):
        raise LoanError(f"the library is closed on {day.isoformat()}")
    allowed, reason = can_borrow(member, current_loans)
    if not allowed:
        raise LoanError(reason)
    return Loan(item, member, day, calendar.loan_end(day, item.loan_days))


def renew(loan: Loan, calendar: OpeningCalendar) -> Loan:
    """Extend a loan by another full loan period, counted from its current due date."""
    if loan.returned is not None:
        raise LoanError("the item has already been returned")
    if loan.renewals >= MAX_RENEWALS:
        raise LoanError("no renewals left")
    new_due = calendar.loan_end(loan.due, loan.item.loan_days)
    return replace(loan, due=new_due, renewals=loan.renewals + 1)


def return_item(loan: Loan, day: date) -> Loan:
    if loan.returned is not None:
        raise LoanError("the item has already been returned")
    if day < loan.start:
        raise LoanError("cannot return before the loan started")
    return replace(loan, returned=day)
