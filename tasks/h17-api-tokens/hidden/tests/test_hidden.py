from authclient import TokenManager


class Clock:
    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        return self.now


def make(latency, ttl, margin=5, start=0.0):
    clock = Clock(start)
    issued = []

    def fetch():
        clock.now += latency
        issued.append(f"tok{len(issued) + 1}")
        return issued[-1], ttl

    return clock, issued, TokenManager(fetch, clock, margin=margin)


def test_very_slow_server():
    clock, issued, tokens = make(latency=100, ttl=300)
    assert tokens.get() == "tok1"
    clock.now = 296
    assert tokens.get() == "tok2"


def test_token_reused_until_margin():
    clock, issued, tokens = make(latency=0, ttl=60)
    tokens.get()
    clock.now = 54
    assert tokens.get() == "tok1"
    clock.now = 55
    assert tokens.get() == "tok2"


def test_expires_in_counts_from_request():
    clock, issued, tokens = make(latency=12, ttl=60, start=1_000)
    tokens.get()
    assert clock.now == 1_012
    assert tokens.expires_in() == 48


def test_refetch_after_invalidate():
    clock, issued, tokens = make(latency=1, ttl=60)
    tokens.get()
    tokens.invalidate()
    assert tokens.get() == "tok2"
    assert tokens.expires_in() == 59


def test_second_token_also_counts_from_request():
    clock, issued, tokens = make(latency=30, ttl=100, margin=0)
    tokens.get()            # requested at 0, valid until 100
    clock.now = 100
    assert tokens.get() == "tok2"   # requested at 100, valid until 200
    clock.now = 199
    assert tokens.get() == "tok2"
    clock.now = 200
    assert tokens.get() == "tok3"
