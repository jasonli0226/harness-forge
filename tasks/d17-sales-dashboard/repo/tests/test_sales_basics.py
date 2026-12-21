from datetime import date

import pytest

from sales import EventStore, QueryCache, daily_report, parse_sales, sales_by_region, slow_movers

DAY = date(2026, 4, 1)
SALES = """\
# day,region,sku,units,amount
2026-04-01,eu,mug,3,36.00
2026-04-01,us,tea,5,22.50
2026-04-01,eu,tea,1,4.50
2026-04-02,us,mug,1,12.00
"""


def test_parse_rejects_unknown_region():
    with pytest.raises(ValueError, match="unknown region"):
        parse_sales("2026-04-01,mars,mug,1,1.00\n")


def test_store_version_counts_changes():
    store = EventStore(parse_sales(SALES))
    assert (len(store), store.version) == (4, 4)


def test_daily_report_once():
    report = daily_report(EventStore(parse_sales(SALES)), QueryCache(), DAY)
    assert report.splitlines() == [
        "Sales 2026-04-01",
        "mug            3       36.00",
        "tea            6       27.00",
        "TOTAL          9       63.00",
    ]


def test_sales_by_region():
    rows = sales_by_region(EventStore(parse_sales(SALES)), QueryCache(), DAY)
    assert rows == [{"region": "eu", "units": 4, "revenue_cents": 4050},
                    {"region": "us", "units": 5, "revenue_cents": 2250}]


def test_slow_movers():
    assert slow_movers(EventStore(parse_sales(SALES)), QueryCache(), DAY, 1) == ["mug"]


def test_cache_hit_counted():
    store, cache = EventStore(parse_sales(SALES)), QueryCache()
    sales_by_region(store, cache, DAY)
    sales_by_region(store, cache, DAY)
    assert (cache.hits, cache.misses) == (1, 1)


def test_schedule_sends_due_reports_once():
    from datetime import datetime
    from sales import ReportSchedule
    schedule = ReportSchedule(EventStore(parse_sales(SALES)), ["ops@example.com"])
    assert len(schedule.run(datetime(2026, 4, 1, 10, 0))) == 1
    assert schedule.run(datetime(2026, 4, 1, 11, 0)) == []
