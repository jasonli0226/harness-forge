from flags import FlagSet, bucket, memoize, parse_rules

RULES = {
    "new-checkout": {"rollout": 50},
    "dark-mode": {"rollout": 50},
    "fast-search": {"rollout": 0},
}


def test_same_user_gets_independent_buckets_per_flag():
    assert bucket("alice", salt="dark-mode") == 42
    assert bucket("alice", salt="new-checkout") == 91


def test_same_user_different_flags():
    flags = FlagSet(parse_rules(RULES))
    assert flags.is_enabled("dark-mode", user="alice") is True
    assert flags.is_enabled("new-checkout", user="alice") is False


def test_enabled_for_lists_each_users_flags():
    flags = FlagSet(parse_rules(RULES))
    assert flags.enabled_for("alice") == ["dark-mode"]
    assert flags.enabled_for("bob") == ["dark-mode", "new-checkout"]
    assert flags.enabled_for("dave") == []


def test_memoize_distinguishes_keyword_arguments():
    @memoize
    def scale(x, *, factor=1):
        return x * factor

    assert scale(2, factor=3) == 6
    assert scale(2, factor=5) == 10
    assert scale(2) == 2


def test_memoize_still_caches_repeat_calls():
    calls = []

    @memoize
    def double(x, *, extra=0):
        calls.append(x)
        return 2 * x + extra

    assert double(4, extra=1) == 9
    assert double(4, extra=1) == 9
    assert calls == [4]
