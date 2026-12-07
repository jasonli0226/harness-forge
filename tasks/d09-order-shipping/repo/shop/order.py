"""Customer orders."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Item:
    name: str
    weight_g: int
    price_cents: int


@dataclass
class Order:
    number: str
    lines: list[Item] = field(default_factory=list)

    def add(self, item: Item) -> None:
        self.lines.append(item)

    def total_weight_g(self) -> int:
        return sum(item.weight_g for item in self.lines)

    def total_price_cents(self) -> int:
        return sum(item.price_cents for item in self.lines)

    def packing_slip(self) -> str:
        """One numbered row per line, in the order the customer added them."""
        rows = [f"Order {self.number}"]
        rows.extend(f"{n}. {item.name}" for n, item in enumerate(self.lines, start=1))
        return "\n".join(rows)
