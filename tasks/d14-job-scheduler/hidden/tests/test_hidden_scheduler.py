from jobs import ManualClock, Scheduler


def make(start=0.0):
    clock = ManualClock(start)
    return clock, Scheduler(clock)


def test_missed_slots_run_once_then_resume_on_grid():
    clock, sched = make()
    sched.every(60, "a", lambda: None)
    clock.set(200)
    assert sched.run_pending() == ["a"]
    clock.set(239)
    assert sched.run_pending() == []
    clock.set(240)
    assert sched.run_pending() == ["a"]
    assert sched.job("a").runs == 2


def test_many_late_ticks_stay_on_grid():
    clock, sched = make()
    sched.every(10, "a", lambda: None)
    results = []
    for t in (13, 27, 31, 40, 49):
        clock.set(t)
        results.append(sched.run_pending())
    assert results == [["a"], ["a"], ["a"], ["a"], []]


def test_same_moment_jobs_keep_insertion_order_after_late_tick():
    clock, sched = make()
    sched.every(10, "b", lambda: None)
    sched.every(10, "a", lambda: None)
    clock.set(10)
    assert sched.run_pending() == ["b", "a"]
    clock.set(25)
    assert sched.run_pending() == ["b", "a"]
    clock.set(30)
    assert sched.run_pending() == ["b", "a"]


def test_grid_starts_when_job_is_added():
    clock, sched = make(start=7)
    sched.every(10, "a", lambda: None)
    clock.set(19)
    assert sched.run_pending() == ["a"]
    assert sched.job("a").next_run == 27


def test_mixed_intervals_after_long_pause():
    clock, sched = make()
    sched.every(10, "fast", lambda: None)
    sched.every(25, "slow", lambda: None)
    clock.set(50)
    assert sched.run_pending() == ["fast", "slow"]
    assert (sched.job("fast").next_run, sched.job("slow").next_run) == (60, 75)
