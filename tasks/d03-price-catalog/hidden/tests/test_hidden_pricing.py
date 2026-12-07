import pytest

from catalog import Catalog, UnknownProduct


def make():
    cat = Catalog()
    cat.add_product("MUG", 1000)
    cat.add_product("CAP", 500)
    return cat


def test_new_tier_applies_after_earlier_lookup():
    cat = make()
    assert cat.unit_price("MUG", 12) == 1000
    cat.add_tier("MUG", 10, 10)
    assert cat.unit_price("MUG", 12) == 900


def test_price_change_for_every_quantity():
    cat = make()
    assert cat.quote([("MUG", 1), ("MUG", 5)]) == 6000
    cat.set_base_price("MUG", 800)
    assert cat.unit_price("MUG", 1) == 800
    assert cat.unit_price("MUG", 5) == 800


def test_removed_product_is_gone():
    cat = make()
    cat.unit_price("CAP", 2)
    cat.remove_product("CAP")
    with pytest.raises(UnknownProduct):
        cat.unit_price("CAP", 2)


def test_readding_a_product_uses_new_price():
    cat = make()
    cat.unit_price("CAP", 3)
    cat.remove_product("CAP")
    cat.add_product("CAP", 450)
    assert cat.unit_price("CAP", 3) == 450


def test_other_products_keep_their_prices():
    cat = make()
    cat.unit_price("CAP", 1)
    cat.set_base_price("MUG", 900)
    assert cat.unit_price("CAP", 1) == 500
    assert cat.quote([("MUG", 2), ("CAP", 2)]) == 2800
