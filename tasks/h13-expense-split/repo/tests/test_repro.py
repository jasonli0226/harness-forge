from splitter import split_expense


def test_shares_add_up():
    shares = split_expense("19.99", ["ann", "bob"])
    assert sum(shares.values()) == 1999
