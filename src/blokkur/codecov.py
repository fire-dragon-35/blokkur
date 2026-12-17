from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import httpx

from blokkur._http import DEFAULT_USER_AGENT, JSONClient

DEFAULT_BASE_URL = "https://api.codecov.io/api/v2"


@dataclass(frozen=True)
class Coverage:
    repo: str
    branch: str | None
    coverage: float | None
    files: int | None
    lines: int | None
    hits: int | None
    misses: int | None
    partials: int | None
    updated: datetime | None
    raw: dict[str, Any] = field(repr=False, compare=False)


class CodecovClient(JSONClient):
    def __init__(
        self,
        token: str | None = None,
        *,
        service: str = "github",
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        max_retries: int = 3,
        backoff: float = 1.0,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        token = token if token is not None else os.environ.get("CODECOV_TOKEN")
        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self.service = service
        super().__init__(
            base_url,
            timeout=timeout,
            max_retries=max_retries,
            backoff=backoff,
            user_agent=user_agent,
            headers=headers,
            transport=transport,
        )

    def __enter__(self) -> "CodecovClient":
        return self

    def get_coverage(self, full_name: str) -> Coverage:
        owner, repo = full_name.split("/", 1)
        data = self._get_json(f"/{self.service}/{owner}/repos/{repo}/")
        totals = data.get("totals") or {}
        updated = data.get("updatestamp")
        return Coverage(
            repo=full_name,
            branch=data.get("branch"),
            coverage=totals.get("coverage"),
            files=totals.get("files"),
            lines=totals.get("lines"),
            hits=totals.get("hits"),
            misses=totals.get("misses"),
            partials=totals.get("partials"),
            updated=datetime.fromisoformat(updated.replace("Z", "+00:00")) if updated else None,
            raw=data,
        )
