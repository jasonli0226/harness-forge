"""Valuing a set of holdings in one currency."""

from decimal import Decimal


def portfolio_value(book, holdings, currency, day):
    """Return the total value of `holdings` ({code: amount}) in `currency`."""
    total = Decimal(0)
    for code, amount in sorted(holdings.items()):
        total += book.convert(amount, code, currency, day)
    return total
