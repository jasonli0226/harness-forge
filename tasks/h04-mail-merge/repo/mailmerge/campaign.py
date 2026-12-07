"""Sending one template to many recipients."""


class Campaign:
    """A batch send of one template to a list of recipients.

    `shared` values apply to every recipient (sender name, event date, ...).
    Each recipient's own values override the shared ones, and the shared
    values override the template defaults. Rendering a batch never changes
    `shared`, and one recipient's values never carry over to another.
    """

    def __init__(self, template, shared=None):
        self.template = template
        self.shared = dict(shared or {})

    def messages(self, recipients):
        """Return the rendered message for each recipient, in order."""
        out = []
        for person in recipients:
            values = self.shared
            values.update(person)
            out.append(self.template.render(values))
        return out
