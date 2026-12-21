from datetime import date

from sales import EventStore, QueryCache, daily_report, parse_sales

SALES = """\
2026-04-01,eu,mug,3,36.00
2026-04-01,us,tea,5,22.50
2026-04-01,eu,tea,1,4.50
"""


def test_report_sent_twice_is_identical():
    store, cache = EventStore(parse_sales(SALES)), QueryCache()
    first = daily_report(store, cache, date(2026, 4, 1))
    assert daily_report(store, cache, date(2026, 4, 1)) == first
