"""Report delivery schedule."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time

from sales.cache import QueryCache
from sales.report import daily_report
from sales.store import EventStore

DEFAULT_SEND_TIMES = (time(9, 0), time(17, 0))


@dataclass
class Delivery:
    """One report sent to one recipient."""

    sent_at: datetime
    recipient: str
    body: str


@dataclass
class ReportSchedule:
    """Sends the daily report to every recipient at each send time.

    The schedule shares one query cache across deliveries, so repeated sends on
    the same day reuse query results until new sales arrive.
    """

    store: EventStore
    recipients: list[str]
    send_times: tuple[time, ...] = DEFAULT_SEND_TIMES
    cache: QueryCache = field(default_factory=QueryCache)
    log: list[Delivery] = field(default_factory=list)

    def due(self, now: datetime) -> list[time]:
        """Send times on `now`'s day that have passed and have not been sent yet."""
        sent = {(d.sent_at.date(), d.sent_at.time()) for d in self.log}
        return [t for t in self.send_times if t <= now.time() and (now.date(), t) not in sent]

    def run(self, now: datetime, day: date | None = None) -> list[Delivery]:
        """Send every due report for `day` (default: `now`'s day)."""
        day = day or now.date()
        new = []
        for send_time in self.due(now):
            body = daily_report(self.store, self.cache, day)
            stamp = datetime.combine(now.date(), send_time)
            new += [Delivery(stamp, recipient, body) for recipient in self.recipients]
        self.log += new
        return new
