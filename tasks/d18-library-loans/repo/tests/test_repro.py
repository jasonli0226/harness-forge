from datetime import date

from library import Member, OpeningCalendar, checkout, fine_cents, parse_items

ITEMS = parse_items("d1,Metropolis,dvd\n")


def test_dvd_returned_a_day_late_is_fined():
    calendar = OpeningCalendar()
    loan = checkout(ITEMS["d1"], Member("c1", "Kim"), date(2026, 5, 4), calendar)
    assert fine_cents(loan, date(2026, 5, 8), calendar) == 25
