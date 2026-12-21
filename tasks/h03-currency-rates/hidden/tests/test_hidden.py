from datetime import date
from decimal import Decimal

import pytest

from fxrates import MissingRate, RateBook, portfolio_value

D1, D2, D3 = date(2026, 3, 2), date(2026, 3, 3), date(2026, 3, 4)
RATES = {
    D1: {"EUR": Decimal("0.80"), "GBP": Decimal("0.50")},
    D2: {"EUR": Decimal("0.90"), "GBP": Decimal("0.60")},
    D3: {"EUR": Decimal("1.00")},
}


class CountingFetch:
    def __init__(self):
        self.calls = []

    def __call__(self, day):
        self.calls.append(day)
        return RATES[day]


def test_interleaved_days():
    book = RateBook("USD", CountingFetch())
    amount = Decimal("10")
    assert book.convert(amount, "USD", "EUR", D1) == Decimal("8.00")
    assert book.convert(amount, "USD", "EUR", D2) == Decimal("9.00")
    assert book.convert(amount, "USD", "EUR", D1) == Decimal("8.00")
    assert book.convert(amount, "EUR", "GBP", D2) == Decimal("6.67")
    assert book.convert(amount, "EUR", "GBP", D1) == Decimal("6.25")


def test_each_day_fetched_once():
    fetch = CountingFetch()
    book = RateBook("USD", fetch)
    for day in (D1, D2, D1, D2, D1):
        book.convert(Decimal("1"), "USD", "EUR", day)
        book.convert(Decimal("1"), "GBP", "EUR", day)
    assert sorted(fetch.calls) == [D1, D2]


def test_missing_rate_on_a_later_day():
    book = RateBook("USD", CountingFetch())
    assert book.convert(Decimal("4"), "GBP", "USD", D1) == Decimal("8.00")
    with pytest.raises(MissingRate):
        book.convert(Decimal("4"), "GBP", "USD", D3)


def test_portfolio_value_per_day():
    book = RateBook("USD", CountingFetch())
    holdings = {"EUR": Decimal("80"), "USD": Decimal("20")}
    assert portfolio_value(book, holdings, "USD", D1) == Decimal("120.00")
    assert portfolio_value(book, holdings, "USD", D3) == Decimal("100.00")
    assert portfolio_value(book, holdings, "USD", D1) == Decimal("120.00")
