"""Walking through paged list endpoints."""

from __future__ import annotations

from collections.abc import Iterator

from apiclient.client import ApiClient

MAX_PAGES = 100


def iter_pages(client: ApiClient, path: str, page_size: int = 50) -> Iterator[list[dict]]:
    """Yield each page's "items" until the server stops returning a "next" cursor.

    The first request has no cursor; each later request passes the previous
    page's "next" value as the "cursor" parameter.
    """
    if not 1 <= page_size <= 200:
        raise ValueError("page_size must be 1-200")
    cursor: str | None = None
    for _ in range(MAX_PAGES):
        params = {"limit": str(page_size)}
        if cursor:
            params["cursor"] = cursor
        body = client.get(path, **params)
        yield list(body.get("items", []))
        cursor = body.get("next")
        if not cursor:
            return
    raise RuntimeError(f"{path} returned more than {MAX_PAGES} pages")


def fetch_all(client: ApiClient, path: str, page_size: int = 50) -> list[dict]:
    """Every item from every page, in order."""
    return [item for page in iter_pages(client, path, page_size) for item in page]
