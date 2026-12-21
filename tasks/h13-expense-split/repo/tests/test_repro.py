from splitter import split_expense


def test_cabin_weekend():
    # zoe stayed two nights, adam one
    shares = split_expense("90.00", ["zoe", "adam"], weights=[2, 1])
    assert shares == {"zoe": 6000, "adam": 3000}
