import pytest

from payroll import (
    TimesheetError, compute_payslips, format_minutes, format_payslip,
    parse_clock, parse_holidays, parse_rates, parse_timesheet,
)

RATES = "a1,Ada,20.00\nb2,Ben,18.50\n"


def test_parse_clock_rejects_24_00():
    with pytest.raises(ValueError):
        parse_clock("24:00")


def test_format_minutes():
    assert format_minutes(485) == "8:05"


def test_day_shift_with_break():
    slip = compute_payslips(parse_timesheet("a1,2026-03-03,09:00,17:30,30\n"), parse_rates(RATES))["a1"]
    assert (slip.regular_minutes, slip.overtime_minutes, slip.gross_cents) == (480, 0, 16000)


def test_long_day_overtime():
    slip = compute_payslips(parse_timesheet("b2,2026-03-03,07:00,17:00\n"), parse_rates(RATES))["b2"]
    assert (slip.regular_minutes, slip.overtime_minutes) == (480, 120)
    assert slip.gross_cents == 20350


def test_overlapping_shifts_rejected():
    with pytest.raises(TimesheetError, match="line 2"):
        parse_timesheet("a1,2026-03-03,09:00,13:00\na1,2026-03-03,12:00,16:00\n")


def test_holiday_day_shift():
    cal = parse_holidays("2026-03-04 Founders Day\n")
    slip = compute_payslips(parse_timesheet("a1,2026-03-04,09:00,13:00\n"), parse_rates(RATES), cal)["a1"]
    assert (slip.holiday_minutes, slip.regular_minutes, slip.gross_cents) == (240, 0, 16000)


def test_format_payslip_mentions_name():
    slip = compute_payslips(parse_timesheet("a1,2026-03-03,09:00,10:00\n"), parse_rates(RATES))["a1"]
    assert format_payslip(slip).splitlines()[0] == "Ada (a1)"
