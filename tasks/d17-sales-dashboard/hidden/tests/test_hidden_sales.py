from datetime import date

from sales import (
    EventStore, QueryCache, Sale, parse_sales, sales_by_product, sales_by_region, slow_movers, to_csv,
)

DAY = date(2026, 4, 1)
SALES = """\
2026-04-01,eu,mug,3,36.00
2026-04-01,us,tea,5,22.50
2026-04-01,eu,tea,1,4.50
2026-04-01,apac,pot,1,40.00
"""


def _setup():
    return EventStore(parse_sales(SALES)), QueryCache()


def test_slow_movers_does_not_reorder_later_queries():
    store, cache = _setup()
    slow_movers(store, cache, DAY)
    assert [r["sku"] for r in sales_by_product(store, cache, DAY)] == ["pot", "mug", "tea"]


def test_csv_export_twice_is_identical():
    store, cache = _setup()
    first = to_csv(store, cache, DAY)
    assert first == "region,units,revenue\neu,4,40.50\napac,1,40.00\nus,5,22.50\n"
    assert to_csv(store, cache, DAY) == first


def test_export_leaves_region_rows_intact():
    store, cache = _setup()
    to_csv(store, cache, DAY)
    assert sales_by_region(store, cache, DAY)[0] == {"region": "eu", "units": 4, "revenue_cents": 4050}


def test_changing_returned_rows_does_not_change_cache():
    store, cache = _setup()
    rows = sales_by_product(store, cache, DAY)
    rows[0]["units"] = 999
    rows.clear()
    assert sales_by_product(store, cache, DAY)[0] == {"sku": "pot", "units": 1, "revenue_cents": 4000}
    assert cache.hits == 1


def test_new_sale_invalidates_cached_rows():
    store, cache = _setup()
    sales_by_product(store, cache, DAY)
    store.add(Sale(DAY, "eu", "pot", 1, 4000))
    assert sales_by_product(store, cache, DAY)[0] == {"sku": "pot", "units": 2, "revenue_cents": 8000}


def test_morning_and_evening_reports_match():
    from datetime import datetime
    from sales import ReportSchedule
    store, _ = _setup()
    deliveries = ReportSchedule(store, ["ops@example.com"]).run(datetime(2026, 4, 1, 18, 0))
    assert len(deliveries) == 2 and deliveries[0].body == deliveries[1].body
    assert deliveries[1].body.splitlines()[-1] == "TOTAL         10      103.00"


def test_day_over_day_after_report():
    from sales import daily_report, day_over_day
    store, cache = _setup()
    store.extend(parse_sales("2026-03-31,eu,mug,1,24.00\n"))
    daily_report(store, cache, DAY)
    assert day_over_day(store, cache, DAY) == {"pot": None, "mug": 50.0, "tea": None}
