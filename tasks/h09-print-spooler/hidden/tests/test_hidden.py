import pytest

from spooler import OutOfToner, PrinterBusy, Spooler


def fail_with(exc):
    def action():
        raise exc
    return action


def test_other_printer_errors_release_and_record():
    spooler = Spooler()
    with pytest.raises(OutOfToner):
        spooler.run("lobby", "a.pdf", fail_with(OutOfToner("black")))
    assert not spooler.is_busy("lobby")
    assert spooler.history == [("a.pdf", "failed")]


def test_unexpected_error_releases_and_propagates():
    spooler = Spooler()
    with pytest.raises(ZeroDivisionError):
        spooler.run("lobby", "b.pdf", lambda: 1 / 0)
    assert not spooler.is_busy("lobby")
    assert spooler.run("lobby", "c.pdf", lambda: 3) == 3
    assert spooler.history == [("b.pdf", "failed"), ("c.pdf", "done")]


def test_claim_releases_on_exception():
    spooler = Spooler()
    with pytest.raises(KeyError):
        with spooler.claim("lab"):
            raise KeyError("x")
    assert not spooler.is_busy("lab")


def test_busy_printer_refused_without_releasing_holder():
    spooler = Spooler()
    with spooler.claim("lab"):
        with pytest.raises(PrinterBusy):
            with spooler.claim("lab"):
                pass
        assert spooler.is_busy("lab")
    assert not spooler.is_busy("lab")


def test_busy_refusal_is_not_recorded_as_a_job_outcome():
    spooler = Spooler()
    with spooler.claim("lab"):
        with pytest.raises(PrinterBusy):
            spooler.run("lab", "d.pdf", lambda: None)
        assert spooler.is_busy("lab")
    assert spooler.history == []


def test_success_path():
    spooler = Spooler()
    assert spooler.run("lab", "e.pdf", lambda: "ok") == "ok"
    assert spooler.history == [("e.pdf", "done")]
    assert not spooler.is_busy("lab")
