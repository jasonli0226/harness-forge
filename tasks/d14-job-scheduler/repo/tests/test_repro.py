from jobs import ManualClock, Scheduler


def test_late_tick_does_not_shift_schedule():
    clock = ManualClock()
    sched = Scheduler(clock)
    sched.every(60, "flush-metrics", lambda: None)
    clock.set(65)
    assert sched.run_pending() == ["flush-metrics"]
    clock.set(120)
    assert sched.run_pending() == ["flush-metrics"]
