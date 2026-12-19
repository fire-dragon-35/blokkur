from __future__ import annotations

from typing import Any

from blokkur.labels.labels_contract import Taxonomy
from blokkur.search.search_contract import SearchInput, without_nulls
from blokkur.search.search_repository import SearchRepository

TABLES = {"mcp": ["mcp_servers"]}


class SearchService:
    def __init__(self, repository: SearchRepository | None = None, taxonomy: Taxonomy | None = None) -> None:
        self.repository = repository or SearchRepository()
        self.taxonomy = taxonomy or Taxonomy.load()

    def labels(self) -> dict[str, Any]:
        return self.repository.labels_overview()

    def search(self, query: SearchInput) -> dict[str, list[dict[str, Any]]]:
        if not query.labels:
            raise ValueError("give at least one label; call labels() for the list")
        if unknown := [label for label in query.labels if label not in self.taxonomy.labels]:
            raise ValueError(f"unknown labels {unknown}; call labels() for the list")
        return {label: [without_nulls(row) for row in self.repository.search_blocks(query.arguments(label))] for label in dict.fromkeys(query.labels)}

    def compare(self, names: list[str]) -> list[dict[str, Any]]:
        if not names or any(":" not in name for name in names):
            raise ValueError("names look like npm:axios, pypi:httpx or mcp:name")
        return [without_nulls(row) for row in self.repository.compare_blocks(names)]

    def get(self, name: str, registry: str | None = None) -> dict[str, Any] | None:
        tables = TABLES.get(registry, ["packages"]) if registry else ["packages", "mcp_servers"]
        row = next((r for table in tables if (r := self.repository.find(table, name, registry))), None)
        return without_nulls(row) if row else None
