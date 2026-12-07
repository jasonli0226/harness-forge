"""Exceptions raised by the warehouse."""


class StockError(Exception):
    """Base class for reservation problems."""


class UnknownSku(StockError):
    def __init__(self, sku: str) -> None:
        super().__init__(f"unknown SKU {sku!r}")
        self.sku = sku


class OutOfStock(StockError):
    def __init__(self, sku: str, wanted: int, available: int) -> None:
        super().__init__(f"{sku}: wanted {wanted}, only {available} available")
        self.sku = sku
        self.wanted = wanted
        self.available = available


class DuplicateOrder(StockError):
    def __init__(self, order_id: str) -> None:
        super().__init__(f"order {order_id!r} already has a reservation")
        self.order_id = order_id
