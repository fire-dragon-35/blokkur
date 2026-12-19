from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CIStatus:
    conclusions: list[str | None]

    @property
    def has_ci(self) -> bool:
        return bool(self.conclusions)

    @property
    def passing_ratio(self) -> float | None:
        decided = [c for c in self.conclusions if c in ("success", "failure")]
        return sum(c == "success" for c in decided) / len(decided) if decided else None
