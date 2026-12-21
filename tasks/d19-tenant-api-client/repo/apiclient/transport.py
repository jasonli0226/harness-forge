"""A fake HTTP transport that records requests and replays scripted responses."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from apiclient.request import Request


@dataclass(frozen=True)
class Response:
    status: int
    body: dict = field(default_factory=dict)


class FakeTransport:
    """Records every request sent and answers with queued responses.

    With no queued response, it answers 200 with an empty body.
    """

    def __init__(self) -> None:
        self.sent: list[Request] = []
        self._queue: deque[Response] = deque()

    def queue(self, *responses: Response) -> None:
        self._queue.extend(responses)

    def send(self, request: Request) -> Response:
        self.sent.append(request)
        return self._queue.popleft() if self._queue else Response(200)

    def clear(self) -> None:
        """Forget recorded requests and queued responses."""
        self.sent.clear()
        self._queue.clear()

    @property
    def last(self) -> Request:
        if not self.sent:
            raise LookupError("nothing has been sent")
        return self.sent[-1]
