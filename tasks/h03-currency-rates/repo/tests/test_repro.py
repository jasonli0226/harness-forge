from datetime import date
from decimal import Decimal

from fxrates import RateBook

RATES = {
    date(2026, 3, 2): {"EUR": Decimal("0.90")},
    date(2026, 3, 3): {"EUR": Decimal("0.95")},
}


def test_rate_follows_the_day():
    book = RateBook("USD", RATES.__getitem__)
    assert book.convert(Decimal("100"), "USD", "EUR", date(2026, 3, 2)) == Decimal("90.00")
    assert book.convert(Decimal("100"), "USD", "EUR", date(2026, 3, 3)) == Decimal("95.00")
