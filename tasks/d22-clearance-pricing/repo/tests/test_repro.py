from datetime import datetime

from pricing import PriceBook, QuoteService, markdown_category, parse_products

PRODUCTS = "spade,Steel spade,garden,20.00\nrake,Leaf rake,garden,12.50\nmop,Mop,cleaning,8.00\n"


def test_quote_after_clearance_markdown():
    book = PriceBook(*parse_products(PRODUCTS), datetime(2026, 6, 1, 8, 0))
    quotes = QuoteService(book)
    assert quotes.quote({"spade": 1}) == 2000
    markdown_category(book, "garden", 30, datetime(2026, 6, 1, 9, 0))
    assert quotes.quote({"spade": 1}) == 1400
