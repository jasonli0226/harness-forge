"""The job queue."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from itertools import count

_ids = count(1)


@dataclass(frozen=True)
class Job:
    tenant: str
    name: str
    id: int = 0


class JobQueue:
    """FIFO queue of jobs. Jobs that cannot start yet can be put back at the front."""

    def __init__(self) -> None:
        self._jobs: deque[Job] = deque()

    def submit(self, tenant: str, name: str) -> Job:
        job = Job(tenant, name, next(_ids))
        self._jobs.append(job)
        return job

    def pop(self) -> Job | None:
        return self._jobs.popleft() if self._jobs else None

    def push_front(self, jobs: list[Job]) -> None:
        """Put `jobs` back at the front, keeping their order."""
        self._jobs.extendleft(reversed(jobs))

    def __len__(self) -> int:
        return len(self._jobs)
