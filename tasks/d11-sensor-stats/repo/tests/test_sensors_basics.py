import pytest

from sensors import iter_readings, per_sensor, summarize

EXPORT = "t1,08:00,18.5\n\nt2,08:00,21.0\nt1,09:00,20.0\n"


def test_summarize_list():
    assert summarize([2.0, 4.0, 9.0]) == {"count": 3, "mean": 5.0, "min": 2.0, "max": 9.0}


def test_summarize_empty():
    assert summarize([]) == {"count": 0, "mean": None, "min": None, "max": None}


def test_per_sensor():
    assert per_sensor(EXPORT) == {
        "t1": {"count": 2, "mean": 19.25, "min": 18.5, "max": 20.0},
        "t2": {"count": 1, "mean": 21.0, "min": 21.0, "max": 21.0},
    }


def test_bad_line_reports_line_number():
    with pytest.raises(ValueError, match="line 2"):
        list(iter_readings("t1,08:00,1\nt1,oops\n"))
