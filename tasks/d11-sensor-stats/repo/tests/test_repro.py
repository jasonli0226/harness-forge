from sensors import daily_report

EXPORT = """\
# greenhouse 3
t1,08:00,18.5
t2,08:00,21.0
t1,09:00,20.0
t2,09:00,22.5
"""


def test_daily_report():
    assert daily_report(EXPORT) == {"count": 4, "mean": 20.5, "min": 18.5, "max": 22.5}
