"""Per-tenant rate limiting."""

from __future__ import annotations

from dataclasses import dataclass

from jobs.bucket import TokenBucket

ROUND_WAIT_TO = 3


@dataclass(frozen=True)
class TenantLimit:
    per_second: float
    burst: int


class RateLimiter:
    """One token bucket per tenant. Tenants without a limit are never throttled.

    `now` arguments are monotonic seconds.
    """

    def __init__(self, limits: dict[str, TenantLimit]):
        self.limits = dict(limits)
        self._buckets: dict[str, TokenBucket] = {}

    def _bucket(self, tenant: str) -> TokenBucket | None:
        limit = self.limits.get(tenant)
        if limit is None:
            return None
        if tenant not in self._buckets:
            self._buckets[tenant] = TokenBucket(limit.per_second, limit.burst)
        return self._buckets[tenant]

    def allow(self, tenant: str, now: float) -> bool:
        """Whether `tenant` may start one job at `now`; uses a token if so."""
        bucket = self._bucket(tenant)
        return True if bucket is None else bucket.take(now)

    def retry_after(self, tenant: str, now: float) -> float:
        """Seconds until `tenant` may start its next job, rounded to milliseconds."""
        bucket = self._bucket(tenant)
        return 0.0 if bucket is None else round(bucket.wait_time(now), ROUND_WAIT_TO)
