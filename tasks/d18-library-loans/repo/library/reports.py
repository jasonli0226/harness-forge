"""Desk reports."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date

from library.loans import Loan


def overdue_on(loans: Iterable[Loan], day: date) -> list[str]:
    """Barcodes of items still out on `day` whose due date has passed, sorted."""
    return sorted(loan.item.barcode for loan in loans
                  if loan.returned is None and loan.due < day)
