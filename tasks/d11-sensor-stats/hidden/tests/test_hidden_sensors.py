from sensors import report_for, summarize

EXPORT = """\
t1,08:00,18.5
t2,08:00,21.0
t1,09:00,20.0
t2,09:00,22.5
"""


def test_report_for_one_sensor():
    assert report_for(EXPORT, "t1") == {"count": 2, "mean": 19.25, "min": 18.5, "max": 20.0}


def test_report_for_unknown_sensor():
    assert report_for(EXPORT, "t9") == {"count": 0, "mean": None, "min": None, "max": None}


def test_summarize_generator():
    values = (v * 2 for v in [1.0, 2.0, 6.0])
    assert summarize(values) == {"count": 3, "mean": 6.0, "min": 2.0, "max": 12.0}


def test_summarize_iterator():
    assert summarize(iter([5.0, 1.0])) == {"count": 2, "mean": 3.0, "min": 1.0, "max": 5.0}
