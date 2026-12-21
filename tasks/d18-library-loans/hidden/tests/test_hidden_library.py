from datetime import date

from library import Member, Notice, OpeningCalendar, checkout, fine_cents, notices_for, overdue_on, parse_items, renew

ITEMS = parse_items("b1,Dune,book\nd1,Metropolis,dvd\n")
KIM = Member("c1", "Kim")


def _dvd_loan(calendar):
    return checkout(ITEMS["d1"], KIM, date(2026, 5, 4), calendar)


def test_dvd_loan_due_on_third_open_day():
    assert _dvd_loan(OpeningCalendar()).due == date(2026, 5, 7)


def test_no_fine_on_the_due_date_and_two_days_late_after():
    calendar = OpeningCalendar()
    loan = _dvd_loan(calendar)
    assert fine_cents(loan, date(2026, 5, 7), calendar) == 0
    assert fine_cents(loan, date(2026, 5, 9), calendar) == 50


def test_due_soon_notice_the_day_before():
    calendar = OpeningCalendar()
    assert notices_for([_dvd_loan(calendar)], date(2026, 5, 6), calendar) == [Notice("c1", "d1", "due-soon")]


def test_overdue_notice_the_day_after():
    calendar = OpeningCalendar()
    assert notices_for([_dvd_loan(calendar)], date(2026, 5, 8), calendar) == [Notice("c1", "d1", "overdue")]


def test_overdue_report_on_friday():
    assert overdue_on([_dvd_loan(OpeningCalendar())], date(2026, 5, 8)) == ["d1"]


def test_renewal_counts_from_due_date():
    calendar = OpeningCalendar()
    assert renew(_dvd_loan(calendar), calendar).due == date(2026, 5, 11)


def test_book_due_date_skips_a_closure():
    calendar = OpeningCalendar([date(2026, 5, 12)])
    loan = checkout(ITEMS["b1"], KIM, date(2026, 5, 4), calendar)
    assert loan.due == date(2026, 5, 21)
