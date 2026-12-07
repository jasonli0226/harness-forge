"""Reading the sensor export format.

One reading per line: `sensor_id,timestamp,value`. Blank lines and lines
starting with '#' are ignored. Exports can be large, so readings are produced
lazily, one at a time.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

FIELDS = 3


@dataclass(frozen=True)
class Reading:
    sensor: str
    timestamp: str
    value: float


def iter_readings(text: str) -> Iterator[Reading]:
    for lineno, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != FIELDS:
            raise ValueError(f"line {lineno}: expected {FIELDS} fields, got {len(parts)}")
        sensor, timestamp, raw = parts
        try:
            value = float(raw)
        except ValueError:
            raise ValueError(f"line {lineno}: bad value {raw!r}") from None
        yield Reading(sensor, timestamp, value)
