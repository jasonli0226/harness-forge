"""Reports built from a sensor export."""

from __future__ import annotations

from sensors.readers import iter_readings
from sensors.stats import summarize


def daily_report(text: str) -> dict:
    """Summary over every reading in the export."""
    return summarize(r.value for r in iter_readings(text))


def report_for(text: str, sensor: str) -> dict:
    """Summary over the readings of one sensor."""
    return summarize(r.value for r in iter_readings(text) if r.sensor == sensor)


def per_sensor(text: str) -> dict[str, dict]:
    """Summary for each sensor, keyed by sensor id."""
    grouped: dict[str, list[float]] = {}
    for reading in iter_readings(text):
        grouped.setdefault(reading.sensor, []).append(reading.value)
    return {sensor: summarize(values) for sensor, values in sorted(grouped.items())}
