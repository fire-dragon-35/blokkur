from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Iterable

import httpx

from blokkur._http import DEFAULT_USER_AGENT, JSONClient

UPSERT_BATCH = 500
READ_PAGE = 1000


class SupabaseStore(JSONClient):
    def __init__(
        self,
        url: str | None = None,
        service_key: str | None = None,
        *,
        timeout: float = 60.0,
        max_retries: int = 3,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        url = url or os.environ.get("SUPABASE_URL")
        key = service_key or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if not url or not key:
            raise ValueError("set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY")
        super().__init__(
            f"{url.rstrip('/')}/rest/v1",
            timeout=timeout,
            max_retries=max_retries,
            user_agent=user_agent,
            headers={"apikey": key, "Authorization": f"Bearer {key}"},
            transport=transport,
        )

    def __enter__(self) -> "SupabaseStore":
        return self

    def upsert(self, table: str, rows: Iterable[dict[str, Any]], conflict: str) -> int:
        stamp = datetime.now(timezone.utc).isoformat()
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

    def rows(self, table: str, columns: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        while True:
            page = self._get_json(
                f"/{table}", params={"select": columns, "order": "registry,name", "limit": READ_PAGE, "offset": len(out)}
            )
            out += page
            if len(page) < READ_PAGE:
                return out

    def call(self, function: str, **arguments: Any) -> Any:
        return self._post_json(f"/rpc/{function}", arguments)

    def save_labels(self, table: str, rows: list[dict[str, Any]]) -> int:
        function = "set_package_labels" if table == "packages" else "set_server_labels"
        return sum(self.call(function, items=rows[s:s + UPSERT_BATCH]) for s in range(0, len(rows), UPSERT_BATCH))

    def save_packages(self, summaries: Iterable[dict[str, Any]]) -> int:
        return self.upsert("packages", summaries, "registry,name")

    def save_mcp_servers(self, summaries: Iterable[dict[str, Any]]) -> int:
        return self.upsert("mcp_servers", summaries, "name")
