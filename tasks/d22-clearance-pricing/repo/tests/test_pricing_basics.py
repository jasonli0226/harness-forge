from datetime import datetime

import pytest

from pricing import (
    MarketplaceFeed, PriceBook, QuoteService, SearchIndex, markdown_category, parse_products, price_on,
)

T0 = datetime(2026, 6, 1, 8, 0)
PRODUCTS = "spade,Steel spade,garden,20.00\nrake,Leaf rake,garden,12.50\nmop,Mop,cleaning,8.00\n"


def _book():
    return PriceBook(*parse_products(PRODUCTS), T0)


def test_markdown_sets_new_price():
    book = _book()
    assert markdown_category(book, "garden", 30, datetime(2026, 6, 1, 9)) == ["rake", "spade"]
    assert (book.price("spade"), book.price("rake"), book.price("mop")) == (1400, 875, 800)


def test_markdown_limit():
    with pytest.raises(ValueError):
        markdown_category(_book(), "garden", 80, T0)


def test_single_reprice_updates_quote():
    book = _book()
    quotes = QuoteService(book)
    quotes.quote({"mop": 2})
    book.set_price("mop", 700, datetime(2026, 6, 1, 9), "supplier")
    assert quotes.quote({"mop": 2}) == 1400


def test_bulk_discount():
    assert QuoteService(_book()).quote({"rake": 10}) == 11875


def test_search_cheapest_first():
    assert SearchIndex(_book()).find("garden") == [("rake", 1250), ("spade", 2000)]


def test_initial_price_on():
    assert price_on(_book(), "spade", datetime(2026, 6, 2)) == 2000


def test_feed_is_cached():
    feed = MarketplaceFeed(_book())
    feed.text()
    assert feed.text().splitlines()[1] == "mop,8.00,GBP" and feed.builds == 1
