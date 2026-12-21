"""The job runner loop."""

from __future__ import annotations

from collections.abc import Callable

from jobs.clock import FakeClock
from jobs.limiter import RateLimiter
from jobs.metrics import Metrics
from jobs.queue import Job, JobQueue


class JobRunner:
    """Starts queued jobs, respecting each tenant's rate limit.

    On each tick the runner goes through the queue once. A job whose tenant
    is over its limit stays queued, in order, and a note records how long
    until that tenant may start again.
    """

    def __init__(self, queue: JobQueue, limiter: RateLimiter, clock: FakeClock,
                 start: Callable[[Job], None], metrics: Metrics | None = None):
        self.queue = queue
        self.limiter = limiter
        self.clock = clock
        self._start = start
        self.metrics = metrics or Metrics()

    def tick(self) -> list[Job]:
        """Start every queued job that is allowed now; returns the started jobs."""
        now = self.clock.now_ms()
        started, held = [], []
        noted: set[str] = set()
        while (job := self.queue.pop()) is not None:
            if self.limiter.allow(job.tenant, now):
                self._start(job)
                self.metrics.started[job.tenant] += 1
                started.append(job)
                continue
            held.append(job)
            self.metrics.throttled[job.tenant] += 1
            if job.tenant not in noted:
                wait = self.limiter.retry_after(job.tenant, now)
                self.metrics.notes.append(f"{job.tenant} throttled, retry in {wait:.3f}s")
                noted.add(job.tenant)
        self.queue.push_front(held)
        return started
