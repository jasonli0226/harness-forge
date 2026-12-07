from datetime import date, timedelta, timezone

from habits import HabitLog

DENVER = timezone(timedelta(hours=-7))


def test_monday_morning_and_tuesday_evening():
    log = HabitLog(DENVER)
    log.check_in("2026-03-02T15:00:00+00:00")  # Monday 08:00 in Denver
    log.check_in("2026-03-04T02:30:00+00:00")  # Tuesday 19:30 in Denver
    assert log.current_streak(date(2026, 3, 3)) == 2
