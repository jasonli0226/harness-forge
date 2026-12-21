from datetime import datetime

from pricing import (
    MarketplaceFeed, PriceBook, SearchIndex, changes_between, changes_by_reason, markdown_category,
    parse_products, price_on,
)

T0, T1 = datetime(2026, 6, 1, 8, 0), datetime(2026, 6, 1, 9, 0)
PRODUCTS = "spade,Steel spade,garden,20.00\nrake,Leaf rake,garden,12.50\nmop,Mop,cleaning,8.00\nbucket,Bucket,cleaning,15.00\n"


def _marked_down():
    book = PriceBook(*parse_products(PRODUCTS), T0)
    index, feed = SearchIndex(book), MarketplaceFeed(book)
    index.find("e")
    feed.text()
    markdown_category(book, "garden", 30, T1)
    return book, index, feed


def test_markdown_bumps_version_once_per_change():
    book, _, _ = _marked_down()
    assert book.version == 2


def test_search_order_after_markdown():
    _, index, _ = _marked_down()
    assert index.find("e") == [("mop", 800), ("rake", 875), ("spade", 1400), ("bucket", 1500)]


def test_feed_rebuilt_after_markdown():
    _, _, feed = _marked_down()
    assert "spade,14.00,GBP" in feed.text().splitlines() and feed.builds == 2


def test_history_records_markdown():
    book, _, _ = _marked_down()
    assert price_on(book, "spade", datetime(2026, 6, 1, 8, 30)) == 2000
    assert price_on(book, "spade", datetime(2026, 6, 1, 10, 0)) == 1400


def test_change_report_lists_clearance():
    book, _, _ = _marked_down()
    assert changes_between(book, T0, datetime(2026, 6, 2)) == [
        "rake 1250 -> 875 (clearance 30%)", "spade 2000 -> 1400 (clearance 30%)",
    ]
    assert changes_by_reason(book) == {"clearance 30%": 2}
