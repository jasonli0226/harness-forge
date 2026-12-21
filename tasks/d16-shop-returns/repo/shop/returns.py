"""Refunds for returned invoice lines."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from shop.invoice import Invoice


class ReturnError(ValueError):
    """A return request cannot be honoured."""


def discount_share(invoice: Invoice, line_total_cents: int) -> int:
    """A line's share of the order discount, in proportion to its total."""
    if invoice.subtotal_cents == 0:
        return 0
    share = Decimal(invoice.discount_cents) * line_total_cents / invoice.subtotal_cents
    return int(share.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def refund_for(invoice: Invoice, positions: list[int]) -> int:
    """Refund in cents for returning whole invoice lines, given by 1-based position.

    Each returned line refunds its total minus its share of the order
    discount. A position may be returned only once per request.
    """
    if len(set(positions)) != len(positions):
        raise ReturnError("a line was listed twice")
    refund = 0
    for position in positions:
        try:
            line = invoice.line(position)
        except IndexError as exc:
            raise ReturnError(str(exc)) from None
        refund += line.total_cents - discount_share(invoice, line.total_cents)
    return refund
