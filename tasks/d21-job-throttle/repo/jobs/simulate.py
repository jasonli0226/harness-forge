"""Replaying arrival patterns against a runner, for capacity planning."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from jobs.runner import JobRunner


@dataclass(frozen=True)
class Arrival:
    at_ms: int
    tenant: str
    name: str


def replay(runner: JobRunner, arrivals: Iterable[Arrival], tick_ms: int, until_ms: int) -> dict[int, int]:
    """Submit arrivals at their times and tick every `tick_ms` until `until_ms`.

    Returns how many jobs started at each tick time (ticks that started
    nothing are left out). The runner's clock must start at 0.
    """
    if tick_ms <= 0:
        raise ValueError("tick_ms must be positive")
    pending = sorted(arrivals, key=lambda a: a.at_ms)
    starts: dict[int, int] = {}
    t = 0
    while t <= until_ms:
        while pending and pending[0].at_ms <= t:
            a = pending.pop(0)
            runner.queue.submit(a.tenant, a.name)
        if started := runner.tick():
            starts[t] = len(started)
        runner.clock.advance_ms(tick_ms)
        t += tick_ms
    return starts
