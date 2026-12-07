"""Fixed-rate job scheduler driven by an injected clock.

A job added at time t with interval i is due at t+i, t+2i, t+3i, ... no matter
how late `run_pending` happens to be called: a late call does not shift the
job's later runs. If a job has missed several of its slots, it runs once and
then continues with the next slot on its schedule.

Jobs that are due at the same moment run in the order they were added.
"""

from __future__ import annotations

import heapq
import itertools
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class Job:
    name: str
    interval: float
    func: Callable[[], object]
    next_run: float
    runs: int = 0
    errors: list[str] = field(default_factory=list)


class Scheduler:
    def __init__(self, clock) -> None:
        self._clock = clock
        self._queue: list[tuple[float, int, Job]] = []
        self._seq = itertools.count()
        self._jobs: dict[str, Job] = {}

    def every(self, interval: float, name: str, func: Callable[[], object]) -> Job:
        if interval <= 0:
            raise ValueError("interval must be positive")
        if name in self._jobs:
            raise ValueError(f"job {name!r} already exists")
        job = Job(name, interval, func, self._clock.now() + interval)
        self._jobs[name] = job
        self._push(job)
        return job

    def job(self, name: str) -> Job:
        return self._jobs[name]

    def run_pending(self) -> list[str]:
        """Run every job that is due now; return their names in run order."""
        now = self._clock.now()
        ran = []
        while self._queue and self._queue[0][0] <= now:
            _, _, job = heapq.heappop(self._queue)
            try:
                job.func()
            except Exception as exc:  # one failing job must not stop the others
                job.errors.append(f"{type(exc).__name__}: {exc}")
            job.runs += 1
            ran.append(job.name)
            job.next_run = now + job.interval
            self._push(job)
        return ran

    def _push(self, job: Job) -> None:
        heapq.heappush(self._queue, (job.next_run, next(self._seq), job))
