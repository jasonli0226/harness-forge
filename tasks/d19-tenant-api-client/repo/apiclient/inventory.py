"""High-level inventory operations."""

from __future__ import annotations

from apiclient.client import ApiClient
from apiclient.pagination import fetch_all

MAX_ADJUSTMENT = 10_000


def list_items(client: ApiClient) -> list[dict]:
    """All stock items, sorted by SKU."""
    return sorted(fetch_all(client, "/items"), key=lambda item: item.get("sku", ""))


def adjust_stock(client: ApiClient, sku: str, delta: int, reason: str) -> dict:
    """Change the stock level of `sku` by `delta` units, with a reason for the audit log."""
    if delta == 0 or abs(delta) > MAX_ADJUSTMENT:
        raise ValueError(f"delta must be non-zero and at most {MAX_ADJUSTMENT} in size")
    if not reason.strip():
        raise ValueError("a reason is required")
    return client.post(f"/items/{sku}/adjustments", {"delta": delta, "reason": reason.strip()})


def low_stock(client: ApiClient, threshold: int) -> list[str]:
    """SKUs whose quantity is below `threshold`."""
    return [item["sku"] for item in list_items(client) if item.get("quantity", 0) < threshold]
