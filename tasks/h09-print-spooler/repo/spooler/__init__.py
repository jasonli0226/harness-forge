"""A small print spooler that tracks busy printers and job outcomes."""

from spooler.errors import OutOfToner, PaperJam, PrinterBusy, PrinterError
from spooler.queue import Spooler

__all__ = ["OutOfToner", "PaperJam", "PrinterBusy", "PrinterError", "Spooler"]
