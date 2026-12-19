from __future__ import annotations

from dataclasses import dataclass
from typing import Any

MAX_LIMIT = 50


@dataclass(frozen=True)
class SearchInput:
    labels: list[str]
    limit: int = 10
    registry: str | None = None

    def arguments(self, label: str) -> dict[str, Any]:
        return {"with_labels": [label], "in_registry": self.registry, "max_results": min(max(self.limit, 1), MAX_LIMIT)}


def without_nulls(row: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in row.items() if value is not None}


def overview(definitions: dict[str, str], counts: dict[str, int]) -> dict[str, Any]:
    areas: dict[str, list[dict[str, Any]]] = {}
    for name, definition in sorted(definitions.items()):
        areas.setdefault(name.split("/", 1)[0], []).append({"label": name, "definition": definition, "blocks": counts.get(name, 0)})
    return {"areas": [{"name": area, "labels": items} for area, items in areas.items()]}
