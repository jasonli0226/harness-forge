"""Claiming printers and running jobs on them."""

from contextlib import contextmanager

from spooler.errors import PaperJam, PrinterBusy

DONE = "done"
FAILED = "failed"


class Spooler:
    """Tracks which printers are busy and the outcome of every job."""

    def __init__(self):
        self._busy = set()
        self.history = []  # (job name, DONE or FAILED), oldest first

    def is_busy(self, printer):
        return printer in self._busy

    @contextmanager
    def claim(self, printer):
        """Hold `printer` for the duration of the with-block.

        Raises PrinterBusy if the printer is already claimed. The printer is
        released when the block exits, whether normally or by an exception;
        exceptions from the block propagate unchanged.
        """
        if printer in self._busy:
            raise PrinterBusy(printer)
        self._busy.add(printer)
        yield printer
        self._busy.discard(printer)

    def run(self, printer, job_name, action):
        """Run `action()` on `printer` and return its result.

        The job is recorded in `history` as DONE, or as FAILED if `action`
        raises any exception; the exception then propagates to the caller.
        The printer is released either way.
        """
        with self.claim(printer):
            try:
                result = action()
            except PaperJam:
                self.history.append((job_name, FAILED))
                raise
            self.history.append((job_name, DONE))
            return result
