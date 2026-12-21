from payroll import (
    compute_payslips, hours_by_day, parse_holidays, parse_rates, parse_timesheet, shift_window,
)
from payroll.clock import parse_clock
from datetime import date, datetime

RATES = "p1,Priya,20.00\n"


def test_shift_window_overnight_starts_on_written_day():
    begin, end = shift_window(date(2026, 3, 2), parse_clock("22:00"), parse_clock("06:00"))
    assert (begin, end) == (datetime(2026, 3, 2, 22, 0), datetime(2026, 3, 3, 6, 0))


def test_hours_by_day_puts_night_shift_on_its_start_date():
    shifts = parse_timesheet("p1,2026-03-01,14:00,22:00\np1,2026-03-02,22:00,06:00,30\n")
    assert hours_by_day(shifts, "p1") == {"2026-03-01": "8:00", "2026-03-02": "7:30"}


def test_night_shift_starting_on_a_holiday_gets_holiday_pay():
    cal = parse_holidays("2026-03-02 Founders Day\n")
    shifts = parse_timesheet("p1,2026-03-01,14:00,22:00\np1,2026-03-02,22:00,06:00\n")
    slip = compute_payslips(shifts, parse_rates(RATES), cal)["p1"]
    assert (slip.regular_minutes, slip.overtime_minutes, slip.holiday_minutes) == (480, 0, 480)
    assert slip.gross_cents == 16000 + 32000


def test_night_shift_before_a_holiday_is_not_holiday_time():
    cal = parse_holidays("2026-03-03 Founders Day\n")
    slip = compute_payslips(parse_timesheet("p1,2026-03-02,22:00,06:00\n"), parse_rates(RATES), cal)["p1"]
    assert (slip.regular_minutes, slip.holiday_minutes) == (480, 0)


def test_two_shifts_on_one_workday_still_earn_overtime():
    shifts = parse_timesheet("p1,2026-03-03,06:00,12:00\np1,2026-03-03,14:00,20:00\n")
    slip = compute_payslips(shifts, parse_rates(RATES))["p1"]
    assert (slip.regular_minutes, slip.overtime_minutes) == (480, 240)


def test_day_shift_and_night_shift_on_same_workday_combine():
    shifts = parse_timesheet("p1,2026-03-03,08:00,14:00\np1,2026-03-03,22:00,04:00\n")
    slip = compute_payslips(shifts, parse_rates(RATES))["p1"]
    assert (slip.regular_minutes, slip.overtime_minutes) == (480, 240)
    assert slip.workdays == (date(2026, 3, 3),)
