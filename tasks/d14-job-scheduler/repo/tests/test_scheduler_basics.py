from jobs import ManualClock, Scheduler


def test_nothing_due_before_first_interval():
    clock = ManualClock()
    sched = Scheduler(clock)
    sched.every(30, "a", lambda: None)
    clock.set(29)
    assert sched.run_pending() == []


def test_failing_job_is_recorded():
    def boom():
        raise RuntimeError("disk full")

    clock = ManualClock()
    sched = Scheduler(clock)
    sched.every(10, "boom", boom)
    clock.set(10)
    assert sched.run_pending() == ["boom"]
    assert sched.job("boom").errors == ["RuntimeError: disk full"]


def test_on_time_ticks():
    clock = ManualClock()
    sched = Scheduler(clock)
    sched.every(10, "a", lambda: None)
    for t in (10, 20, 30):
        clock.set(t)
        assert sched.run_pending() == ["a"]
