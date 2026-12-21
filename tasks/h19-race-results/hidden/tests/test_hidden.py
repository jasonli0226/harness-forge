from results import Finisher, format_time, standings


def test_rounding_carries_into_hours():
    assert format_time(3599.6) == "1:00:00"
    assert format_time(7199.5) == "2:00:00"


def test_rounding_carries_in_long_times():
    assert format_time(3719.9) == "1:02:00"


def test_half_second_rounds_up():
    assert format_time(59.5) == "1:00"
    assert format_time(0.5) == "0:01"


def test_rounding_still_applies():
    assert format_time(59.7) == "1:00"
    assert format_time(61.4) == "1:01"
    assert format_time(3600) == "1:00:00"


def test_standings_gaps():
    rows = standings([
        Finisher(7, "Ana", 3540.0),
        Finisher(3, "Ben", 3599.7),
        Finisher(5, "Cy", 3540.0),
    ])
    assert rows == [
        (1, "Cy", "59:00", ""),
        (1, "Ana", "59:00", ""),
        (3, "Ben", "1:00:00", "+1:00"),
    ]


def test_gap_carries():
    rows = standings([Finisher(1, "A", 600.0), Finisher(2, "B", 659.6)])
    assert rows[1] == (2, "B", "11:00", "+1:00")
