from __future__ import annotations

import os

import httpx

from blokkur.core.http_client import JSONClient


class SupabaseClient(JSONClient):
    URL_ENV: tuple[str, ...] = ()
    KEY_ENV: tuple[str, ...] = ()

    def __init__(self, url: str | None = None, key: str | None = None, *, transport: httpx.BaseTransport | None = None) -> None:
        url = url or next((v for name in self.URL_ENV if (v := os.environ.get(name))), None)
        key = key or next((v for name in self.KEY_ENV if (v := os.environ.get(name))), None)
        if not url or not key:
            raise ValueError(f"set {self.URL_ENV[0]} and {self.KEY_ENV[0]}")
        super().__init__(
            base_url=f"{url.rstrip('/')}/rest/v1",
            headers={"apikey": key, "Authorization": f"Bearer {key}"},
            transport=transport,
        )
