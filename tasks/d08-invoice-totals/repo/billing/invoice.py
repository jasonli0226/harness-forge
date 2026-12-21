"""Invoice model and rendering."""

from __future__ import annotations

from dataclasses import dataclass, field

from billing.money import format_cents, percent_of, to_cents

DESCRIPTION_WIDTH = 24


@dataclass(frozen=True)
class LineItem:
    description: str
    unit_price: float
    qty: int = 1

    def amount_cents(self) -> int:
        return to_cents(self.unit_price) * self.qty


@dataclass
class Invoice:
    number: str
    tax_rate_pct: float = 0.0
    lines: list[LineItem] = field(default_factory=list)
    discount_cents: int = 0

    def add_line(self, description: str, unit_price: float, qty: int = 1) -> LineItem:
        if qty < 1:
            raise ValueError("qty must be at least 1")
        item = LineItem(description, unit_price, qty)
        self.lines.append(item)
        return item

    def subtotal_cents(self) -> int:
        return sum(line.amount_cents() for line in self.lines)

    def taxable_cents(self) -> int:
        return max(self.subtotal_cents() - self.discount_cents, 0)

    def tax_cents(self) -> int:
        return percent_of(self.taxable_cents(), self.tax_rate_pct)

    def total_cents(self) -> int:
        return self.taxable_cents() + self.tax_cents()

    def total_display(self) -> str:
        return format_cents(self.total_cents())

    def render(self) -> str:
        rows = [f"Invoice {self.number}"]
        for line in self.lines:
            label = f"{line.qty} x {line.description}"[:DESCRIPTION_WIDTH]
            rows.append(f"{label:<{DESCRIPTION_WIDTH}} {format_cents(line.amount_cents()):>12}")
        if self.discount_cents:
            rows.append(f"{'Discount':<{DESCRIPTION_WIDTH}} {format_cents(-self.discount_cents):>12}")
        rows.append(f"{'Tax':<{DESCRIPTION_WIDTH}} {format_cents(self.tax_cents()):>12}")
        rows.append(f"{'Total':<{DESCRIPTION_WIDTH}} {self.total_display():>12}")
        return "\n".join(rows)
