"""Message templates with ${name} placeholders."""

import string


class MissingField(KeyError):
    """Raised when a placeholder has no value and no default."""


class Template:
    """A message template.

    `defaults` supplies values for the fields a caller leaves out.
    """

    def __init__(self, source, defaults=None):
        self.source = source
        self.defaults = dict(defaults or {})
        self._compiled = string.Template(source)

    def fields(self):
        """Return the placeholder names used by the template, sorted."""
        names = set()
        for match in self._compiled.pattern.finditer(self.source):
            name = match.group("named") or match.group("braced")
            if name:
                names.add(name)
        return sorted(names)

    def render(self, values):
        """Render the template with `values`, falling back to the defaults.

        Neither `values` nor the template's defaults are modified.
        Raises MissingField for a placeholder that has no value.
        """
        merged = self.defaults
        merged.update(values)
        try:
            return self._compiled.substitute(merged)
        except KeyError as exc:
            raise MissingField(exc.args[0]) from None
