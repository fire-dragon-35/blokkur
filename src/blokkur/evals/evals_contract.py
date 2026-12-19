from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class GoldQuery:
    question: str
    expected: list[str]


@dataclass(frozen=True)
class QueryResult:
    query: GoldQuery
    picked: list[str]
    found: list[str]

    @property
    def rate(self) -> float:
        return len(self.found) / len(self.query.expected)

    @property
    def missing(self) -> list[str]:
        return [name for name in self.query.expected if name not in self.found]


@dataclass
class Validation:
    kept: list[dict] = field(default_factory=list)
    changed: int = 0
    dropped: list[str] = field(default_factory=list)
