"""Reader for the app's INI-style settings files."""

from settings.parser import SettingsError, loads

__all__ = ["SettingsError", "loads"]
