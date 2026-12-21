from sensors import daily_report, report_for

EXPORT = """\
# greenhouse 4
t1,08:00,18.5

t2,08:00,21.0
t1,09:00,20.0
t2,09:00,22.5
t3,09:00,17.0
"""


def test_report_for_one_sensor():
    assert report_for(EXPORT, "t1") == {"count": 2, "mean": 19.25, "min": 18.5, "max": 20.0}


def test_report_for_sensor_with_one_reading():
    assert report_for(EXPORT, "t3") == {"count": 1, "mean": 17.0, "min": 17.0, "max": 17.0}


def test_report_for_unknown_sensor():
    assert report_for(EXPORT, "t9") == {"count": 0, "mean": None, "min": None, "max": None}


def test_daily_report_skips_comments_and_blank_lines():
    assert daily_report(EXPORT) == {"count": 5, "mean": 19.8, "min": 17.0, "max": 22.5}


def test_daily_report_empty_export():
    assert daily_report("# nothing yet\n") == {"count": 0, "mean": None, "min": None, "max": None}
