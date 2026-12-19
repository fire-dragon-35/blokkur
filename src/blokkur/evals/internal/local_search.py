from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from blokkur.store.store_repository import StoreRepository


class LocalSearch:
    def __init__(self, labels_file: Path, store: StoreRepository) -> None:
        self.rows = [json.loads(line) for line in labels_file.read_text().splitlines() if line.strip()]
        scores = {
            (r["registry"], r["name"]): r["rank_score"]
            for table in ("packages", "mcp_servers")
            for r in store.rows(table, "registry,name,rank_score")
        }
        for row in self.rows:
            row["rank_score"] = scores.get((row["registry"], row["name"]))

    def search_blocks(self, arguments: dict[str, Any]) -> list[dict[str, Any]]:
        wanted = set(arguments["with_labels"])
        hits = [r for r in self.rows if wanted & set(r["labels"])]
        hits.sort(key=lambda r: (-len(wanted & set(r["primary_labels"])), -len(wanted & set(r["labels"])), r["rank_score"] is None, -(r["rank_score"] or 0), r["name"]))
        return hits[: arguments["max_results"]]
