from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, UTC
from typing import Any
from collections.abc import Mapping

PILLARS = {"adoption": 0.35, "maintenance": 0.25, "quality": 0.15, "security": 0.25}
SEVERITY_COST = {"critical": 1.0, "high": 0.6, "moderate": 0.3, "low": 0.1, "unknown": 0.3}
PENALTY = 0.3
NEUTRAL = 0.5


@dataclass(frozen=True)
class AdoptionProfile:
    logs: tuple[tuple[str, float], ...]


PACKAGE_ADOPTION = AdoptionProfile((("downloads_last_month", 7), ("dependents", 5), ("dependent_repos", 6), ("stars", 5)))
SERVER_ADOPTION = AdoptionProfile((("downloads_last_month", 6), ("stars", 4)))


@dataclass(frozen=True)
class Component:
    inputs: list[float | None]

    @property
    def value(self) -> float:
        known = [v for v in self.inputs if v is not None]
        return (sum(known) + (len(self.inputs) - len(known)) * NEUTRAL) / len(self.inputs)


class RankScore:
    def __init__(
        self,
        fields: Mapping[str, Any],
        *,
        now: datetime | None = None,
        profile: AdoptionProfile = PACKAGE_ADOPTION,
    ) -> None:
        self.profile = profile
        self.f = fields
        self.now = now or datetime.now(UTC)

    @property
    def value(self) -> float | None:
        if all(v is None for v in self._adoption_inputs()):
            return None
        total = sum(weight * getattr(self, pillar)() for pillar, weight in PILLARS.items())
        return round(100 * total * (PENALTY if self.f.get("deprecated") else 1), 1)

    def fields(self) -> dict[str, float | None]:
        return {"raw_score": self.value, **{f"{p}_score": round(100 * getattr(self, p)(), 1) for p in PILLARS}}

    def _adoption_inputs(self) -> list[float | None]:
        trend = self.f.get("download_trend")
        return [
            *(self._log(key, decades) for key, decades in self.profile.logs),
            None if trend is None else min(max(0.5 + trend, 0.0), 1.0),
        ]

    def adoption(self) -> float:
        return Component(self._adoption_inputs()).value

    def maintenance(self) -> float:
        if self.f.get("archived"):
            return 0.0
        return Component(
            [
                self._fresh("last_push", 365),
                self._fresh("published", 730),
                self._log("commits_last_year", 3),
                self._log("contributors", 2),
                self._ratio("scorecard_maintained", 10),
            ]
        ).value

    def quality(self) -> float:
        return Component([self._bonus("ci_passing_ratio"), self._bonus("coverage"), self._ratio("scorecard_ci_tests", 10)]).value

    def security(self) -> float:
        return Component([self._ratio("scorecard", 10), self._vulnerabilities()]).value

    def _vulnerabilities(self) -> float | None:
        if self.f.get("known_vulnerabilities") is None:
            return None
        by_severity = self.f.get("vulnerabilities_by_severity") or {}
        return max(0.0, 1 - sum(SEVERITY_COST[k] * n for k, n in by_severity.items()))

    def _ratio(self, key: str, scale: float) -> float | None:
        n = self.f.get(key)
        return None if n is None else min(n / scale, 1.0)

    def _bonus(self, key: str) -> float | None:
        n = self.f.get(key)
        return None if n is None else max(min(n, 1.0), NEUTRAL)

    def _log(self, key: str, decades: float) -> float | None:
        n = self.f.get(key)
        return None if n is None else min(math.log10(n + 1) / decades, 1.0)

    def _fresh(self, key: str, days: float) -> float | None:
        stamp = self.f.get(key)
        if not stamp:
            return None
        when = datetime.fromisoformat(stamp)
        age = (self.now - (when if when.tzinfo else when.replace(tzinfo=UTC))).days
        return max(0.0, 1 - age / days)
