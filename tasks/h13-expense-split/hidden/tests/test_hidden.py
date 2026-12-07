from splitter import split_expense


def test_refund_adds_up():
    shares = split_expense("-19.99", ["ann", "bob"])
    assert shares == {"ann": -1000, "bob": -999}


def test_more_awkward_amounts():
    for text, cents in [("4.35", 435), ("0.29", 29), ("1,234.57", 123457),
                        ("$8.20", 820), ("-4.35", -435), ("-0.29", -29)]:
        shares = split_expense(text, ["a", "b", "c"])
        assert sum(shares.values()) == cents, text


def test_weighted_split():
    shares = split_expense("10.01", ["ann", "bob"], weights=[2, 1])
    assert shares == {"ann": 667, "bob": 334}


def test_whole_dollars():
    assert split_expense("30", ["a", "b", "c"]) == {"a": 1000, "b": 1000, "c": 1000}


def test_single_cent_amounts():
    assert split_expense("0.07", ["a", "b"]) == {"a": 4, "b": 3}
