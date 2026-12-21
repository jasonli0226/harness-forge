"""Retrying requests the server could not handle right now."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from apiclient.request import Request
from apiclient.transport import Response

RETRY_STATUSES = frozenset({429, 502, 503, 504})


@dataclass(frozen=True)
class RetryPolicy:
    """Up to `attempts` tries; waits double from `base_delay_s` between tries."""

    attempts: int = 3
    base_delay_s: float = 0.5

    def delays(self) -> list[float]:
        return [self.base_delay_s * 2 ** i for i in range(self.attempts - 1)]

    def run(self, send: Callable[[Request], Response], request: Request,
            sleep: Callable[[float], None]) -> Response:
        """Send `request`, retrying on retryable statuses; returns the last response."""
        response = send(request)
        for delay in self.delays():
            if response.status not in RETRY_STATUSES:
                break
            sleep(delay)
            response = send(request)
        return response
