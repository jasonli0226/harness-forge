from jobs import Arrival, FakeClock, JobQueue, JobRunner, RateLimiter, parse_limits, replay

LIMITS = "acme = 5/s burst 5\nbeta = 1/s burst 1\n"


def _runner():
    clock, queue, started = FakeClock(), JobQueue(), []
    return JobRunner(queue, RateLimiter(parse_limits(LIMITS)), clock, started.append), started


def _trickle(runner, tenant, n, gap_ms=10):
    for i in range(n):
        runner.queue.submit(tenant, f"job-{i}")
        runner.tick()
        runner.clock.advance_ms(gap_ms)


def test_limiter_works_in_seconds():
    limiter = RateLimiter(parse_limits(LIMITS))
    assert limiter.allow("beta", 100.0) and not limiter.allow("beta", 100.5)
    assert limiter.retry_after("beta", 100.5) == 0.5
    assert limiter.allow("beta", 101.0)


def test_throttle_note_says_when_to_retry():
    runner, _ = _runner()
    _trickle(runner, "acme", 20)
    assert runner.metrics.notes[0] == "acme throttled, retry in 0.150s"


def test_held_jobs_start_after_a_second():
    runner, started = _runner()
    _trickle(runner, "acme", 20)
    runner.clock.advance_ms(1000)
    runner.tick()
    assert len(started) == 10 and len(runner.queue) == 10


def test_tenants_are_limited_separately():
    runner, started = _runner()
    for tenant in ("acme", "beta") * 3:
        runner.queue.submit(tenant, "x")
    runner.tick()
    assert runner.metrics.summary() == {"acme": (3, 0), "beta": (1, 2)}


def test_replay_spreads_starts_over_time():
    runner, _ = _runner()
    arrivals = [Arrival(i * 10, "beta", str(i)) for i in range(5)]
    assert replay(runner, arrivals, tick_ms=250, until_ms=3000) == {0: 1, 1000: 1, 2000: 1, 3000: 1}
