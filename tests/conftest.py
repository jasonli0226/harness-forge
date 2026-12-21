import shutil

import pytest

BWRAP_MISSING = shutil.which("bwrap") is None


def pytest_configure(config):
    config.addinivalue_line("markers", "bwrap: test runs commands inside the bwrap sandbox")


def pytest_collection_modifyitems(config, items):
    if not BWRAP_MISSING:
        return
    skip = pytest.mark.skip(reason="bwrap is not installed; sandboxed tests cannot run")
    for item in items:
        if "bwrap" in item.keywords:
            item.add_marker(skip)
