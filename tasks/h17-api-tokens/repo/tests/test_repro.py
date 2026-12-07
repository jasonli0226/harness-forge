from authclient import TokenManager


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_no_expired_token_after_slow_fetch():
    clock = Clock()
    issued = []

    def fetch():
        clock.now += 20  # the auth server takes 20 s to answer
        issued.append(f"tok{len(issued) + 1}")
        return issued[-1], 60

    tokens = TokenManager(fetch, clock)
    assert tokens.get() == "tok1"
    clock.now = 58  # tok1 expired at t=60, so it is only good for 2 more seconds
    assert tokens.get() == "tok2"
