from splitter import split_expense


def test_weights_follow_their_people():
    shares = split_expense("10.00", ["walt", "bea", "cy"], weights=[1, 2, 2])
    assert shares == {"bea": 400, "cy": 400, "walt": 200}


def test_same_person_listed_twice():
    shares = split_expense("60.00", ["Ann", "bob", "ann "], weights=[1, 1, 1])
    assert shares == {"Ann": 4000, "bob": 2000}


def test_equal_split_of_odd_cents():
    assert split_expense("0.07", ["bob", "amy"]) == {"amy": 4, "bob": 3}
    assert split_expense("0.07", ["bob", "Amy", "BOB"]) == {"Amy": 4, "bob": 3}


def test_weighted_refund():
    shares = split_expense("-9.00", ["zed", "al"], weights=[2, 1])
    assert shares == {"zed": -600, "al": -300}


def test_amount_formats():
    for text, cents in [("$1,234.57", 123457), ("-0.29", -29), ("19.99", 1999), ("4.5", 450)]:
        shares = split_expense(text, ["c", "a", "b"], weights=[3, 1, 1])
        assert sum(shares.values()) == cents, text
