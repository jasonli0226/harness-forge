"""Public holidays."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class HolidayCalendar:
    """A set of holiday dates with their names."""

    names: dict[date, str] = field(default_factory=dict)

    def is_holiday(self, day: date) -> bool:
        return day in self.names

    def name_of(self, day: date) -> str | None:
        return self.names.get(day)

    def __len__(self) -> int:
        return len(self.names)


def parse_holidays(text: str) -> HolidayCalendar:
    """Holidays from lines of "YYYY-MM-DD Name". Blank and "#" lines are skipped."""
    names: dict[date, str] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        day_text, _, name = line.partition(" ")
        try:
            day = date.fromisoformat(day_text)
        except ValueError:
            raise ValueError(f"holiday line {number}: bad date {day_text!r}") from None
        names[day] = name.strip() or "Holiday"
    return HolidayCalendar(names)
