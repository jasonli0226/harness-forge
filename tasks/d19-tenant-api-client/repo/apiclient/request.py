"""Building requests."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import urlencode

from apiclient.config import ClientConfig

METHODS = ("GET", "POST", "PUT", "DELETE")


@dataclass(frozen=True)
class Request:
    """A request as it goes on the wire. `headers` is a snapshot at build time."""

    method: str
    url: str
    headers: dict[str, str]
    body: dict | None = None


def build_request(config: ClientConfig, method: str, path: str,
                  params: Mapping[str, str] | None = None, body: dict | None = None,
                  headers: Mapping[str, str] | None = None) -> Request:
    """A request for `path` with the config's headers plus any extra `headers`."""
    method = method.upper()
    if method not in METHODS:
        raise ValueError(f"unsupported method {method!r}")
    if body is not None and method in ("GET", "DELETE"):
        raise ValueError(f"{method} requests cannot have a body")
    url = config.url(path)
    if params:
        url += "?" + urlencode(sorted(params.items()))
    merged = {**config.headers, **(headers or {})}
    return Request(method, url, merged, body)
