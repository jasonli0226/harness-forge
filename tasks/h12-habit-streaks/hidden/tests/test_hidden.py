from datetime import date, timedelta, timezone

from habits import HabitLog, checkins_per_weekday, local_day

DENVER = timezone(timedelta(hours=-7))
TOKYO = timezone(timedelta(hours=9))


def test_local_day_converts_offsets():
    assert local_day("2026-03-04T02:30:00+00:00", DENVER) == date(2026, 3, 3)
    assert local_day("2026-03-03T09:00:00+09:00", DENVER) == date(2026, 3, 2)
    assert local_day("2026-03-02T20:00:00-05:00", TOKYO) == date(2026, 3, 3)
    assert local_day("2026-03-02T12:00:00+00:00", timezone.utc) == date(2026, 3, 2)


def test_weekday_summary_in_user_timezone():
    stamps = ["2026-03-03T03:00:00+00:00", "2026-03-03T18:00:00+00:00"]
    counts = checkins_per_weekday(stamps, DENVER)
    assert counts["Mon"] == 1 and counts["Tue"] == 1
    assert sum(counts.values()) == 2


def test_longest_streak_with_late_evenings():
    log = HabitLog(DENVER)
    for stamp in ["2026-03-02T05:00:00+00:00",   # Sun 22:00
                  "2026-03-02T16:00:00+00:00",   # Mon 09:00
                  "2026-03-04T04:00:00+00:00",   # Tue 21:00
                  "2026-03-04T23:00:00+00:00"]:  # Wed 16:00
        log.check_in(stamp)
    assert log.longest_streak() == 4


def test_two_checkins_same_local_day():
    log = HabitLog(DENVER)
    log.check_in("2026-03-03T14:00:00+00:00")  # Tue 07:00
    log.check_in("2026-03-04T05:00:00+00:00")  # Tue 22:00
    assert log.days == {date(2026, 3, 3)}


def test_streak_counts_yesterday():
    log = HabitLog(TOKYO)
    log.check_in("2026-03-01T16:00:00+00:00")  # Mon 01:00 in Tokyo
    assert log.current_streak(date(2026, 3, 3)) == 1
