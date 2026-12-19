from __future__ import annotations

import os
from datetime import datetime, timedelta, UTC

import httpx

from blokkur.core.http_client import APIError, JSONClient, NotFoundError

MAX_AGE = timedelta(days=365)


class CodecovClient(JSONClient):
    BASE_URL = "https://api.codecov.io/api/v2"
    MAX_RETRIES = 3
    BACKOFF = 1.0

    def __init__(self, token: str | None = None, *, transport: httpx.BaseTransport | None = None) -> None:
        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        super().__init__(headers=headers, transport=transport)

    @classmethod
    def from_env(cls) -> CodecovClient:
        return cls(os.environ.get("CODECOV_TOKEN"))

    def coverage(self, full_name: str) -> float | None:
        owner, repo = full_name.split("/", 1)
        try:
            data = self._get_json(f"/github/{owner}/repos/{repo}/")
        except NotFoundError:
            return None
        except APIError as error:
            if str(error).startswith("HTTP 403"):
                return None
            raise
        value = (data.get("totals") or {}).get("coverage")
        stamp = data.get("updatestamp")
        if value is None or not stamp:
            return None
        if datetime.now(UTC) - datetime.fromisoformat(stamp.replace("Z", "+00:00")) > MAX_AGE:
            return None
        return round(value / 100, 4)
