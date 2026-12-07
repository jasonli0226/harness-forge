import pytest

from flags import FlagSet, parse_rules


def test_disabled_flag_is_off():
    flags = FlagSet(parse_rules({"beta": {"enabled": False}}))
    assert flags.is_enabled("beta", user="ops") is False


def test_allow_list_wins_over_rollout():
    flags = FlagSet(parse_rules({"beta": {"rollout": 0, "allow": ["ops"]}}))
    assert flags.is_enabled("beta", user="ops") is True


def test_bad_rollout_rejected():
    with pytest.raises(ValueError):
        parse_rules({"beta": {"rollout": 150}})
