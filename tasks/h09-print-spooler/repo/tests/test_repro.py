import pytest

from spooler import PaperJam, Spooler


def jam():
    raise PaperJam("tray 2")


def test_printer_usable_after_paper_jam():
    spooler = Spooler()
    with pytest.raises(PaperJam):
        spooler.run("lobby", "report.pdf", jam)
    assert spooler.run("lobby", "memo.pdf", lambda: "printed") == "printed"
