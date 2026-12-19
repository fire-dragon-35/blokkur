from __future__ import annotations

import hashlib
import secrets
from typing import Any

from blokkur.keys.internal.api_keys_repository import ApiKeysRepository
from blokkur.keys.keys_contract import PREFIX, TIERS, NewKey


class KeysService:
    def __init__(self, repository: ApiKeysRepository | None = None) -> None:
        self.repository = repository or ApiKeysRepository()

    def close(self) -> None:
        self.repository.close()

    def __enter__(self) -> KeysService:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def create(self, tier: str, owner: str, name: str | None = None) -> NewKey:
        if tier not in TIERS:
            raise ValueError(f"tier must be one of {', '.join(TIERS)}")
        key = PREFIX + secrets.token_urlsafe(32)
        digest = hashlib.sha256(key.encode()).hexdigest()
        return NewKey(self.repository.insert(owner, name or owner, digest, tier), key, tier, owner)

    def listing(self) -> list[dict[str, Any]]:
        return self.repository.listing()

    def revoke(self, key_id: str) -> bool:
        return self.repository.revoke(key_id)
