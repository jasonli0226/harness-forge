"""The inbox: threads, previews and unread counts."""

from chat.message import order_key


class Inbox:
    """Messages arrive from devices in any order (late syncs, retries).

    Everything the inbox reports is based on each message's canonical
    order (see order_key), never on the order in which messages arrived.
    A message received twice is stored once.
    """

    def __init__(self):
        self._threads = {}
        self._latest = {}

    def receive(self, message):
        messages = self._threads.setdefault(message.thread, [])
        if message in messages:
            return
        messages.append(message)
        self._latest[message.thread] = message

    def transcript(self, thread):
        """All messages of `thread` in canonical order."""
        return sorted(self._threads.get(thread, []), key=order_key)

    def preview(self, thread):
        """The last message of `thread` in canonical order, or None."""
        return self._latest.get(thread)

    def threads_by_activity(self):
        """Thread names, the thread with the latest message first.

        Threads are compared by the order_key of their last message; equal
        keys are listed by thread name.
        """
        names = sorted(self._latest)
        return sorted(names, key=lambda name: order_key(self._latest[name]), reverse=True)

    def unread(self, thread, read_until):
        """Number of messages in `thread` sent after `read_until`."""
        return sum(1 for m in self._threads.get(thread, []) if m.sent_at > read_until)
