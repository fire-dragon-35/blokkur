from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import httpx

from blokkur._http import DEFAULT_USER_AGENT, JSONClient
from blokkur.pypi import normalize_name

DEFAULT_BASE_URL = "https://pypistats.org/api"


@dataclass(frozen=True)
class RecentDownloads:
    package: str
    last_day: int
    last_week: int
    last_month: int


@dataclass(frozen=True)
class DailyDownloads:
    date: date
    downloads: int


class PyPIStatsClient(JSONClient):
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        *,
        timeout: float = 30.0,
        max_retries: int = 4,
        backoff: float = 1.0,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        super().__init__(
            base_url,
            timeout=timeout,
            max_retries=max_retries,
            backoff=backoff,
            user_agent=user_agent,
            transport=transport,
        )

    def __enter__(self) -> "PyPIStatsClient":
        return self

    def recent(self, name: str) -> RecentDownloads:
        package = normalize_name(name)
        data = self._get_json(f"/packages/{package}/recent")["data"]
        return RecentDownloads(
            package=package,
            last_day=data.get("last_day") or 0,
            last_week=data.get("last_week") or 0,
            last_month=data.get("last_month") or 0,
        )

    def daily(self, name: str, *, include_mirrors: bool = False) -> list[DailyDownloads]:
        package = normalize_name(name)
        data = self._get_json(
            f"/packages/{package}/overall",
            params={"mirrors": str(include_mirrors).lower()},
        )["data"]
        wanted = "with_mirrors" if include_mirrors else "without_mirrors"
        rows = [
            DailyDownloads(date=date.fromisoformat(row["date"]), downloads=row["downloads"])
            for row in data
            if row.get("category") == wanted
        ]
        return sorted(rows, key=lambda r: r.date)
