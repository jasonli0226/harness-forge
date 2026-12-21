"""Pay rates and multipliers."""

from __future__ import annotations

from decimal import Decimal

from payroll.models import Employee

OVERTIME_MULTIPLIER = Decimal("1.5")
HOLIDAY_MULTIPLIER = Decimal("2")
REGULAR_MINUTES_PER_WORKDAY = 480


def parse_rates(text: str) -> dict[str, Employee]:
    """Employees from lines of "code,name,hourly rate" (rate in currency units).

    The rate is stored in cents, e.g. "20.50" -> 2050. Blank and "#" lines are
    skipped, and a code may appear only once.
    """
    employees: dict[str, Employee] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 3:
            raise ValueError(f"rate line {number}: expected 3 fields")
        code, name, rate_text = parts
        if code in employees:
            raise ValueError(f"rate line {number}: duplicate code {code!r}")
        cents = Decimal(rate_text) * 100
        if cents != cents.to_integral_value() or cents <= 0:
            raise ValueError(f"rate line {number}: bad rate {rate_text!r}")
        employees[code] = Employee(code, name, int(cents))
    return employees
