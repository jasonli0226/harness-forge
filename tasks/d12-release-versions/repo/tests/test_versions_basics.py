import pytest

from versions import Version, latest, parse_version, sort_versions


def test_parse_with_v_prefix():
    assert parse_version("v1.2.3") == Version(1, 2, 3)


def test_numeric_ordering():
    assert sort_versions(["1.10.0", "1.9.0", "1.2.10"]) == ["1.2.10", "1.9.0", "1.10.0"]


def test_bad_version():
    with pytest.raises(ValueError):
        parse_version("1.2")


def test_latest_of_nothing():
    assert latest([]) is None
