"""Turn shifts into payslips."""

from __future__ import annotations

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from payroll.holidays import HolidayCalendar
from payroll.models import Employee, Payslip, Shift
from payroll.rates import HOLIDAY_MULTIPLIER, OVERTIME_MULTIPLIER
from payroll.rules import holiday_minutes, minutes_by_workday, split_regular_overtime, working_shifts

ONE = Decimal("1")


def gross_cents(rate_cents: int, minutes: int, multiplier: Decimal = ONE) -> int:
    """Pay in cents for `minutes` at an hourly rate, rounded half up to a cent."""
    amount = Decimal(rate_cents) * minutes / 60 * multiplier
    return int(amount.quantize(ONE, rounding=ROUND_HALF_UP))


def payslip_for(employee: Employee, shifts: list[Shift], calendar: HolidayCalendar) -> Payslip:
    """One employee's payslip.

    Holiday shifts are paid entirely at the holiday multiplier. On the other
    workdays, regular minutes are paid at the base rate and overtime at the
    overtime multiplier.
    """
    regular, overtime = split_regular_overtime(minutes_by_workday(working_shifts(shifts, calendar)))
    holiday = holiday_minutes(shifts, calendar)
    gross = (gross_cents(employee.rate_cents, regular)
             + gross_cents(employee.rate_cents, overtime, OVERTIME_MULTIPLIER)
             + gross_cents(employee.rate_cents, holiday, HOLIDAY_MULTIPLIER))
    days = tuple(sorted({s.workday for s in shifts}))
    return Payslip(employee, regular, overtime, holiday, gross, days)


def compute_payslips(
    shifts: list[Shift], employees: dict[str, Employee], calendar: HolidayCalendar | None = None,
) -> dict[str, Payslip]:
    """Payslips for every employee with at least one shift, keyed by code.

    A shift for an employee code missing from `employees` is an error.
    """
    calendar = calendar or HolidayCalendar()
    grouped: dict[str, list[Shift]] = defaultdict(list)
    for shift in shifts:
        if shift.employee not in employees:
            raise KeyError(f"no rate for employee {shift.employee!r}")
        grouped[shift.employee].append(shift)
    return {code: payslip_for(employees[code], group, calendar)
            for code, group in sorted(grouped.items())}
