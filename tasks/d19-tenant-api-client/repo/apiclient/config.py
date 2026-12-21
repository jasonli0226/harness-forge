"""Client configuration."""

from __future__ import annotations

from collections.abc import Mapping

DEFAULT_HEADERS = {"Accept": "application/json", "User-Agent": "inventory-client/2.3"}
DEFAULT_TIMEOUT_S = 10.0


class ClientConfig:
    """Where and how a client talks to the API.

    Each config owns its headers: changing the headers of one config never
    affects another config or `DEFAULT_HEADERS`. When no headers are given,
    a config starts with the default headers.
    """

    def __init__(self, base_url: str, headers: Mapping[str, str] | None = None,
                 timeout_s: float = DEFAULT_TIMEOUT_S):
        if not base_url.startswith(("http://", "https://")):
            raise ValueError(f"base_url must be http(s): {base_url!r}")
        if timeout_s <= 0:
            raise ValueError("timeout_s must be positive")
        self.base_url = base_url.rstrip("/")
        self.headers = headers if headers is not None else DEFAULT_HEADERS
        self.timeout_s = timeout_s

    def with_headers(self, extra: Mapping[str, str]) -> ClientConfig:
        """A new config like this one, with `extra` headers added or replaced."""
        return ClientConfig(self.base_url, {**self.headers, **extra}, self.timeout_s)

    def __repr__(self) -> str:
        names = ", ".join(sorted(self.headers))
        return f"ClientConfig({self.base_url!r}, headers=[{names}], timeout_s={self.timeout_s})"

    def url(self, path: str) -> str:
        if not path.startswith("/"):
            raise ValueError(f"path must start with '/': {path!r}")
        return self.base_url + path
