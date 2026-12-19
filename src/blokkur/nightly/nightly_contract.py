from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Callable

LOCK_NAME = "nightly.lock"
BUDGET = 5.0
BATCH = 250
SKIP_FRESH_HOURS = 20.0


@dataclass(frozen=True)
class Phase:
    name: str
    run: Callable[[], dict[str, float]]


@dataclass
class NightlyReport:
    seconds: float = 0.0
    totals: dict[str, float] = field(default_factory=dict)
    failed: list[str] = field(default_factory=list)

    def line(self) -> str:
        t = self.totals
        minutes = self.seconds / 60
        return (
            f"nightly: refreshed {t.get('packages', 0):.0f} packages and {t.get('servers', 0):.0f} servers, "
            f"{len(self.failed)} phases failed{' (' + ', '.join(self.failed) + ')' if self.failed else ''}, "
            f"relabelled {t.get('relabelled', 0):.0f}, label cost ${t.get('cost', 0):.2f}, total {minutes:.1f}m"
        )
