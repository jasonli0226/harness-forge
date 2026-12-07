"""Errors raised by printers and by the spooler."""


class PrinterError(Exception):
    """A printer reported a fault while printing."""


class PaperJam(PrinterError):
    """Paper is stuck in the printer."""


class OutOfToner(PrinterError):
    """The printer has run out of toner."""


class PrinterBusy(RuntimeError):
    """The printer is already claimed by another job."""
