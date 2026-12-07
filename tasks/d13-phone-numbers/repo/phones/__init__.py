"""Phone number handling for the contacts service."""

from phones.normalize import InvalidNumber, format_display, normalize, same_number

__all__ = ["InvalidNumber", "format_display", "normalize", "same_number"]
