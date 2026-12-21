"""Token buckets."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TokenBucket:
    """A bucket that refills at `rate` tokens per second, up to `capacity`.

    Times passed to its methods are monotonic seconds. The bucket starts full
    and its clock starts at the first time it is given.
    """

    rate: float
    capacity: float
    tokens: float = field(init=False)
    last: float | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        if self.rate <= 0 or self.capacity < 1:
            raise ValueError("rate must be positive and capacity at least 1")
        self.tokens = self.capacity

    def _refill(self, now: float) -> None:
        if self.last is not None:
            if now < self.last:
                raise ValueError("time went backwards")
            self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now

    def take(self, now: float, n: float = 1) -> bool:
        """Remove `n` tokens if available at time `now`; True if they were taken."""
        self._refill(now)
        if self.tokens >= n:
            self.tokens -= n
            return True
        return False

    def wait_time(self, now: float, n: float = 1) -> float:
        """Seconds from `now` until `n` tokens will be available (0 if already)."""
        self._refill(now)
        missing = n - self.tokens
        return 0.0 if missing <= 0 else missing / self.rate
