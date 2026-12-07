from catalog import Catalog


def test_price_change_is_visible():
    cat = Catalog()
    cat.add_product("MUG-01", 1000)
    assert cat.unit_price("MUG-01") == 1000
    cat.set_base_price("MUG-01", 1200)
    assert cat.unit_price("MUG-01") == 1200
