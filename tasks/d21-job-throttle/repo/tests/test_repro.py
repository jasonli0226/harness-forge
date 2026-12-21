from jobs import FakeClock, JobQueue, JobRunner, RateLimiter, parse_limits


def test_acme_limited_to_its_burst():
    clock, queue, started = FakeClock(), JobQueue(), []
    runner = JobRunner(queue, RateLimiter(parse_limits("acme = 5/s burst 5")), clock, started.append)
    for i in range(20):
        queue.submit("acme", f"export-{i}")
        runner.tick()
        clock.advance_ms(10)
    assert len(started) == 5
