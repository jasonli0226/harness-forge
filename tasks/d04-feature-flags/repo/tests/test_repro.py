from flags import FlagSet, parse_rules


def test_rollout_differs_per_user():
    flags = FlagSet(parse_rules({"new-checkout": {"rollout": 50}}))
    assert flags.is_enabled("new-checkout", user="bob") is True
    assert flags.is_enabled("new-checkout", user="alice") is False
