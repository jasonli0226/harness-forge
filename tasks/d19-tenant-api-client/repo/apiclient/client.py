"""The API client."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from apiclient.config import ClientConfig
from apiclient.request import build_request
from apiclient.retry import RetryPolicy
from apiclient.transport import FakeTransport, Response


class ApiError(RuntimeError):
    def __init__(self, status: int, body: dict):
        super().__init__(f"API error {status}: {body.get('error', 'unknown')}")
        self.status = status
        self.body = body


class ApiClient:
    """Sends requests built from its config through a transport."""

    def __init__(self, config: ClientConfig, transport: FakeTransport,
                 retry: RetryPolicy | None = None, sleep: Callable[[float], None] = lambda s: None):
        self.config = config
        self.transport = transport
        self.retry = retry or RetryPolicy()
        self._sleep = sleep

    def _call(self, method: str, path: str, params: Mapping[str, str] | None = None,
              body: dict | None = None) -> dict:
        request = build_request(self.config, method, path, params, body)
        response: Response = self.retry.run(self.transport.send, request, self._sleep)
        if response.status >= 400:
            raise ApiError(response.status, response.body)
        return response.body

    def get(self, path: str, **params: str) -> dict:
        return self._call("GET", path, params or None)

    def post(self, path: str, body: dict) -> dict:
        return self._call("POST", path, body=body)

    def delete(self, path: str) -> dict:
        return self._call("DELETE", path)
