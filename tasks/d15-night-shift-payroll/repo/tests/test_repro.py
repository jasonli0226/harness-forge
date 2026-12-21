from payroll import compute_payslips, parse_rates, parse_timesheet

RATES = "p1,Priya,20.00\n"
TIMESHEET = """\
p1,2026-03-01,14:00,22:00
p1,2026-03-02,22:00,06:00
"""


def test_night_shift_is_not_overtime():
    slip = compute_payslips(parse_timesheet(TIMESHEET), parse_rates(RATES))["p1"]
    assert (slip.regular_minutes, slip.overtime_minutes) == (960, 0)
