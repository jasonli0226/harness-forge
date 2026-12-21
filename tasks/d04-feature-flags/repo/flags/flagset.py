"""Flag rules and evaluation."""

from __future__ import annotations

import zlib
from dataclasses import dataclass, field

from flags.memo import memoize

ROLLOUT_BUCKETS = 100
FULL_ROLLOUT = 100


@memoize
def bucket(user: str, salt: str = "") -> int:
    """Stable bucket in [0, 100) for a user. `salt` keeps flags independent."""
    return zlib.crc32(f"{salt}:{user}".encode()) % ROLLOUT_BUCKETS


@dataclass(frozen=True)
class Rule:
    enabled: bool = True
    rollout: int = FULL_ROLLOUT  # percentage of users who get the flag
    allow: frozenset[str] = field(default_factory=frozenset)


def parse_rules(config: dict[str, dict]) -> dict[str, Rule]:
    """Build rules from plain config, e.g. {"beta": {"rollout": 20, "allow": ["ops"]}}."""
    rules = {}
    for name, raw in config.items():
        rollout = int(raw.get("rollout", FULL_ROLLOUT))
        if not 0 <= rollout <= FULL_ROLLOUT:
            raise ValueError(f"{name}: rollout must be 0-100, got {rollout}")
        rules[name] = Rule(
            enabled=bool(raw.get("enabled", True)),
            rollout=rollout,
            allow=frozenset(raw.get("allow", ())),
        )
    return rules


class FlagSet:
    def __init__(self, rules: dict[str, Rule]) -> None:
        self._rules = dict(rules)

    def names(self) -> list[str]:
        return sorted(self._rules)

    @memoize
    def is_enabled(self, name: str, *, user: str | None = None) -> bool:
        rule = self._rules.get(name)
        if rule is None or not rule.enabled:
            return False
        if user is not None and user in rule.allow:
            return True
        if rule.rollout >= FULL_ROLLOUT:
            return True
        if user is None:
            return False
        return bucket(user, salt=name) < rule.rollout

    def enabled_for(self, user: str) -> list[str]:
        """Names of all flags that are on for `user`."""
        return [name for name in self.names() if self.is_enabled(name, user=user)]
