from results import format_time


def test_rounding_carries_into_minutes():
    assert format_time(119.7) == "2:00"
