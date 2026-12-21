"""Text report of runner metrics."""

from __future__ import annotations

from jobs.metrics import Metrics


def metrics_report(metrics: Metrics, last_notes: int = 5) -> str:
    """A table of started/throttled counts per tenant, then the most recent notes."""
    lines = [f"{'tenant':<12}{'started':>9}{'throttled':>11}"]
    for tenant, (started, throttled) in metrics.summary().items():
        lines.append(f"{tenant:<12}{started:>9}{throttled:>11}")
    if metrics.notes:
        lines.append("recent:")
        lines += [f"  {note}" for note in metrics.notes[-last_notes:]]
    return "\n".join(lines)
