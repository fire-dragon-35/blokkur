from __future__ import annotations

from datetime import datetime, UTC
from typing import Any
from collections.abc import Iterable

from blokkur.sources.supabase_client import SupabaseClient

UPSERT_BATCH = 500
READ_PAGE = 1000
LABEL_FUNCTIONS = {"packages": "set_package_labels", "mcp_servers": "set_server_labels"}


class StoreRepository(SupabaseClient):
    URL_ENV = ("SUPABASE_URL",)
    KEY_ENV = ("SUPABASE_SERVICE_ROLE_KEY",)
    TIMEOUT = 60.0
    MAX_RETRIES = 3

    def save_packages(self, summaries: Iterable[dict[str, Any]]) -> int:
        return self._upsert("packages", summaries, "registry,name")

    def save_mcp_servers(self, summaries: Iterable[dict[str, Any]]) -> int:
        return self._upsert("mcp_servers", summaries, "name")

    def save_scores(self, table: str, rows: list[dict[str, Any]], conflict: str = "name") -> int:
        for start in range(0, len(rows), UPSERT_BATCH):
            self._request(
                "POST",
                f"/{table}",
                params={"on_conflict": conflict},
                json=rows[start:start + UPSERT_BATCH],
                headers={"Prefer": "resolution=merge-duplicates,return=minimal"},
            )
        return len(rows)

    def assign_scores(self) -> None:
        self._request("POST", "/rpc/assign_scores", json={})

    def save_labels(self, table: str, rows: list[dict[str, Any]]) -> int:
        return sum(
            self._post_json(f"/rpc/{LABEL_FUNCTIONS[table]}", {"items": rows[s:s + UPSERT_BATCH]})
            for s in range(0, len(rows), UPSERT_BATCH)
        )

    def rows(self, table: str, columns: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        while True:
            page = self._get_json(
                f"/{table}", params={"select": columns, "order": "registry,name", "limit": READ_PAGE, "offset": len(out)}
            )
            out += page
            if len(page) < READ_PAGE:
                return out

    def _upsert(self, table: str, rows: Iterable[dict[str, Any]], conflict: str) -> int:
        stamp = datetime.now(UTC).isoformat()
        rows = [{**row, "updated_at": stamp} for row in rows]
        for start in range(0, len(rows), UPSERT_BATCH):
            self._request(
                "POST",
                f"/{table}",
                params={"on_conflict": conflict},
                json=rows[start:start + UPSERT_BATCH],
                headers={"Prefer": "resolution=merge-duplicates,return=minimal"},
            )
        return len(rows)
