from __future__ import annotations

from datetime import datetime, UTC
from typing import Any

from blokkur.sources.supabase_client import SupabaseClient


class ApiKeysRepository(SupabaseClient):
    URL_ENV = ("SUPABASE_URL",)
    KEY_ENV = ("SUPABASE_SERVICE_ROLE_KEY",)

    def insert(self, owner: str, name: str, key_hash: str, tier: str) -> str:
        response = self._request(
            "POST",
            "/api_keys",
            json={"owner_email": owner, "name": name, "key_hash": key_hash, "tier": tier},
            headers={"Prefer": "return=representation"},
        )
        return response.json()[0]["id"]

    def listing(self) -> list[dict[str, Any]]:
        return self._get_json(
            "/api_keys", params={"select": "id,owner_email,name,tier,created_at,revoked_at", "order": "created_at"}
        )

    def revoke(self, key_id: str) -> bool:
        response = self._request(
            "PATCH",
            "/api_keys",
            params={"id": f"eq.{key_id}", "revoked_at": "is.null"},
            json={"revoked_at": datetime.now(UTC).isoformat()},
            headers={"Prefer": "return=representation"},
        )
        return bool(response.json())
