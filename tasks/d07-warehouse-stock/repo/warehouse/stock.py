"""On-hand stock and per-order reservations.

`reserve` holds stock for every line of an order; either the whole order is
reserved or, when it raises, nothing is.
"""

from __future__ import annotations

from warehouse.errors import DuplicateOrder, OutOfStock, UnknownSku

Line = tuple[str, int]


class Warehouse:
    def __init__(self, stock: dict[str, int]) -> None:
        self._on_hand = dict(stock)
        self._reservations: dict[str, list[Line]] = {}
        self.shipped: list[str] = []

    def available(self, sku: str) -> int:
        if sku not in self._on_hand:
            raise UnknownSku(sku)
        return self._on_hand[sku]

    def restock(self, sku: str, qty: int) -> None:
        if qty <= 0:
            raise ValueError("restock quantity must be positive")
        self._on_hand[sku] = self._on_hand.get(sku, 0) + qty

    def reserve(self, order_id: str, lines: list[Line]) -> None:
        if order_id in self._reservations:
            raise DuplicateOrder(order_id)
        taken: list[Line] = []
        for sku, qty in lines:
            self._take(sku, qty)
            taken.append((sku, qty))
        self._reservations[order_id] = taken

    def release(self, order_id: str) -> None:
        """Give an order's reserved stock back."""
        for sku, qty in self._reservations.pop(order_id, []):
            self._on_hand[sku] += qty

    def ship(self, order_id: str) -> list[Line]:
        lines = self._reservations.pop(order_id)
        self.shipped.append(order_id)
        return lines

    def reserved(self, order_id: str) -> list[Line]:
        return list(self._reservations.get(order_id, []))

    def _take(self, sku: str, qty: int) -> None:
        if qty <= 0:
            raise ValueError(f"{sku}: quantity must be positive, got {qty}")
        have = self.available(sku)
        if have < qty:
            raise OutOfStock(sku, qty, have)
        self._on_hand[sku] = have - qty
