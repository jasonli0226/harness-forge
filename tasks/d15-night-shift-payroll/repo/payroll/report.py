"""Human-readable payroll output."""

from __future__ import annotations

from collections.abc import Iterable

from payroll.clock import format_minutes
from payroll.models import Payslip, Shift
from payroll.rules import minutes_by_workday


def hours_by_day(shifts: Iterable[Shift], employee: str) -> dict[str, str]:
    """One employee's worked time per workday, as {"YYYY-MM-DD": "H:MM"}."""
    mine = [s for s in shifts if s.employee == employee]
    return {day.isoformat(): format_minutes(m) for day, m in minutes_by_workday(mine).items()}


def _money(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def format_payslip(slip: Payslip) -> str:
    """A short multi-line payslip, e.g. for printing."""
    lines = [
        f"{slip.employee.name} ({slip.employee.code})",
        f"  regular   {format_minutes(slip.regular_minutes):>7}",
        f"  overtime  {format_minutes(slip.overtime_minutes):>7}",
        f"  holiday   {format_minutes(slip.holiday_minutes):>7}",
        f"  gross     {_money(slip.gross_cents):>7}",
    ]
    return "\n".join(lines)
