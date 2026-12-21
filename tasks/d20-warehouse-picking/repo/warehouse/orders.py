"""Customer orders."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class OrderLine:
    sku: str
    quantity: int


@dataclass(frozen=True)
class Order:
    number: str
    customer: str
    lines: tuple[OrderLine, ...]
    express: bool = False


def parse_orders(text: str) -> list[Order]:
    """Orders from lines of "order,customer,sku,quantity[,express]".

    Lines with the same order number form one order, in line order. An order
    is express if any of its lines says so.
    """
    lines: dict[str, list[OrderLine]] = defaultdict(list)
    customers: dict[str, str] = {}
    express: dict[str, bool] = defaultdict(bool)
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) not in (4, 5):
            raise ValueError(f"order line {number}: expected 4 or 5 fields")
        order, customer, sku, quantity = parts[:4]
        if customers.setdefault(order, customer) != customer:
            raise ValueError(f"order line {number}: {order} has two customers")
        if not quantity.isdigit() or int(quantity) == 0:
            raise ValueError(f"order line {number}: bad quantity {quantity!r}")
        lines[order].append(OrderLine(sku, int(quantity)))
        express[order] |= len(parts) == 5 and parts[4] == "express"
    return [Order(o, customers[o], tuple(ls), express[o]) for o, ls in lines.items()]
