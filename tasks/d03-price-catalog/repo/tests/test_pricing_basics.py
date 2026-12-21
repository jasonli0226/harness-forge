import pytest

from catalog import Catalog, UnknownProduct


def test_tier_discount():
    cat = Catalog()
    cat.add_product("PEN", 200)
    cat.add_tier("PEN", 10, 25)
    assert cat.unit_price("PEN", 9) == 200
    assert cat.unit_price("PEN", 10) == 150


def test_quote_sums_lines():
    cat = Catalog()
    cat.add_product("PEN", 200)
    cat.add_product("PAD", 350)
    assert cat.quote([("PEN", 3), ("PAD", 2)]) == 1300


def test_unknown_sku():
    with pytest.raises(UnknownProduct):
        Catalog().unit_price("NOPE")
