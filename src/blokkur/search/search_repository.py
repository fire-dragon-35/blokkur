from __future__ import annotations

from typing import Any

from blokkur.sources.supabase_client import SupabaseClient


class SearchRepository(SupabaseClient):
    URL_ENV = ("BLOKKUR_SUPABASE_URL", "SUPABASE_URL")
    KEY_ENV = ("BLOKKUR_SUPABASE_ANON_KEY", "SUPABASE_ANON_KEY")

    def search_blocks(self, arguments: dict[str, Any]) -> list[dict[str, Any]]:
        return self._post_json("/rpc/search_blocks", arguments)

    def labels_overview(self) -> dict[str, Any]:
        return self._post_json("/rpc/labels_overview", {})

    def compare_blocks(self, names: list[str]) -> list[dict[str, Any]]:
        return self._post_json("/rpc/compare_blocks", {"names": names})

    def find(self, table: str, name: str, registry: str | None = None) -> dict[str, Any] | None:
        params = {"select": "*", "name": f"eq.{name}", "limit": 1}
        if registry and table == "packages":
            params["registry"] = f"eq.{registry}"
        rows = self._get_json(f"/{table}", params=params)
        return rows[0] if rows else None
