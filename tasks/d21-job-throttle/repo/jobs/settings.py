"""Loading tenant limits from the settings file."""

from __future__ import annotations

from jobs.limiter import TenantLimit


def parse_limits(text: str) -> dict[str, TenantLimit]:
    """Limits from lines of "tenant = <per second>/s burst <n>", e.g. "acme = 5/s burst 5"."""
    limits: dict[str, TenantLimit] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        tenant, sep, spec = (part.strip() for part in line.partition("="))
        words = spec.split()
        if not sep or len(words) != 3 or words[1] != "burst" or not words[0].endswith("/s"):
            raise ValueError(f"limits line {number}: expected 'tenant = N/s burst M'")
        try:
            per_second, burst = float(words[0][:-2]), int(words[2])
        except ValueError:
            raise ValueError(f"limits line {number}: bad numbers") from None
        if per_second <= 0 or burst < 1:
            raise ValueError(f"limits line {number}: limits must be positive")
        limits[tenant] = TenantLimit(per_second, burst)
    return limits
