"""A chat inbox that merges messages synced from several devices."""

from chat.inbox import Inbox
from chat.message import Message, order_key

__all__ = ["Inbox", "Message", "order_key"]
