from datetime import date

import pytest

from library import (
    HoldShelf, LoanError, Member, OpeningCalendar, can_borrow, checkout, fine_cents, parse_items, renew,
)

ITEMS = parse_items("b1,Dune,book\nd1,Metropolis,dvd\n")


def test_sundays_are_closed():
    assert OpeningCalendar().next_open_day(date(2026, 5, 9)) == date(2026, 5, 11)


def test_nth_open_day_skips_closures():
    calendar = OpeningCalendar([date(2026, 5, 5)])
    assert calendar.nth_open_day_after(date(2026, 5, 4), 2) == date(2026, 5, 7)


def test_cannot_lend_on_a_closed_day():
    with pytest.raises(LoanError, match="closed"):
        checkout(ITEMS["b1"], Member("c1", "Kim"), date(2026, 5, 10), OpeningCalendar())


def test_loan_limit():
    assert can_borrow(Member("c2", "Lee", "child"), 5) == (False, "loan limit reached")


def test_fine_is_capped():
    calendar = OpeningCalendar()
    loan = checkout(ITEMS["d1"], Member("c1", "Kim"), date(2026, 5, 4), calendar)
    assert fine_cents(loan, date(2026, 7, 1), calendar) == 300


def test_only_two_renewals():
    calendar = OpeningCalendar()
    loan = checkout(ITEMS["b1"], Member("c1", "Kim"), date(2026, 5, 4), calendar)
    loan = renew(renew(loan, calendar), calendar)
    with pytest.raises(LoanError, match="no renewals"):
        renew(loan, calendar)


def test_hold_pickup_deadline():
    shelf = HoldShelf(OpeningCalendar())
    assert shelf.place("d1", "c9") == 1
    assert shelf.item_returned("d1", date(2026, 5, 7)) == ("c9", date(2026, 5, 11))
