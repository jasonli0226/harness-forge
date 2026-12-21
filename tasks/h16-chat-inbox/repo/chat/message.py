"""Chat messages and their canonical order."""

from typing import NamedTuple


class Message(NamedTuple):
    thread: str
    sender: str
    sent_at: int  # seconds since the epoch, from the sender's device
    seq: int      # per-sender counter
    text: str


def order_key(message):
    """Canonical position of a message within its thread.

    Messages are ordered by send time; messages sent in the same second are
    ordered by sender, then by the sender's sequence number.
    """
    return (message.sent_at, message.sender, message.seq)
