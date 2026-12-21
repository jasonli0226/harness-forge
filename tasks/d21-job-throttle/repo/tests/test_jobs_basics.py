import pytest

from jobs import FakeClock, JobQueue, JobRunner, Metrics, RateLimiter, TokenBucket, metrics_report, parse_limits


def test_bucket_refills_per_second():
    bucket = TokenBucket(rate=2, capacity=2)
    assert bucket.take(10.0) and bucket.take(10.0) and not bucket.take(10.0)
    assert bucket.take(10.5)
    assert bucket.wait_time(10.5) == 0.5


def test_parse_limits():
    limits = parse_limits("# tenants\nacme = 5/s burst 5\nbeta = 0.5/s burst 1  # slow\n")
    assert (limits["beta"].per_second, limits["beta"].burst) == (0.5, 1)


def test_parse_limits_rejects_garbage():
    with pytest.raises(ValueError, match="line 1"):
        parse_limits("acme = fast\n")


def test_unlimited_tenant_always_runs():
    clock, queue, started = FakeClock(), JobQueue(), []
    runner = JobRunner(queue, RateLimiter({}), clock, started.append)
    for i in range(30):
        queue.submit("free", str(i))
    runner.tick()
    assert len(started) == 30 and len(queue) == 0


def test_burst_at_one_instant():
    clock, queue, started = FakeClock(), JobQueue(), []
    runner = JobRunner(queue, RateLimiter(parse_limits("acme = 5/s burst 5")), clock, started.append)
    for i in range(8):
        queue.submit("acme", str(i))
    runner.tick()
    assert [j.name for j in started] == ["0", "1", "2", "3", "4"] and len(queue) == 3


def test_metrics_report_header():
    assert metrics_report(Metrics()).splitlines()[0] == "tenant        started  throttled"
