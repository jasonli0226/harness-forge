import pytest

from settings import SettingsError, loads

SAMPLE = """\
# app settings
name = demo
[server]
port = 8080   # default port
debug = yes
ratio = 0.5
"""


def test_sections_and_types():
    data = loads(SAMPLE)
    assert data[""] == {"name": "demo"}
    assert data["server"] == {"port": 8080, "debug": True, "ratio": 0.5}


def test_missing_equals_reports_line():
    with pytest.raises(SettingsError) as err:
        loads("[a]\njunk\n")
    assert err.value.lineno == 2
