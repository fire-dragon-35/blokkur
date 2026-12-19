from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any
from urllib.parse import quote

from blokkur.core.http_client import JSONClient, NotFoundError

REGISTRY_URL = "https://registry.npmjs.org"
BULK = 128


@dataclass(frozen=True)
class NpmManifest:
    version: str | None
    description: str | None
    license: str | None
    repository_url: str | None

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> NpmManifest:
        repo = data.get("repository")
        if isinstance(repo, dict):
            repo = repo.get("url")
        if not repo and isinstance(data.get("bugs"), dict):
            repo = data["bugs"].get("url")
        license_ = data.get("license")
        return cls(
            version=data.get("version"),
            description=data.get("description"),
            license=license_ if isinstance(license_, str) else None,
            repository_url=repo or data.get("homepage"),
        )


class NpmClient(JSONClient):
    BASE_URL = "https://api.npmjs.org"
    TIMEOUT = 15.0
    MAX_RETRIES = 2
    MAX_WAIT = 10.0

    def history(self, package: str, days: int, today: date | None = None) -> dict[str, int]:
        return self._daily(self._get_json(f"/downloads/range/{self._period(days, today)}/{package}"))

    def history_bulk(self, packages: list[str], days: int, today: date | None = None) -> dict[str, dict[str, int] | None]:
        out: dict[str, dict[str, int] | None] = {}
        unique = list(dict.fromkeys(packages))
        for start in range(0, len(unique), BULK):
            chunk = unique[start:start + BULK]
            if len(chunk) == 1:
                try:
                    out[chunk[0]] = self.history(chunk[0], days, today)
                except NotFoundError:
                    out[chunk[0]] = None
                continue
            data = self._get_json(f"/downloads/range/{self._period(days, today)}/{','.join(chunk)}")
            for name in chunk:
                entry = data.get(name)
                out[name] = self._daily(entry) if entry else None
        return out

    def last_month_bulk(self, packages: list[str]) -> dict[str, int | None]:
        out: dict[str, int | None] = {}
        unique = list(dict.fromkeys(packages))
        for start in range(0, len(unique), BULK):
            chunk = unique[start:start + BULK]
            if len(chunk) == 1:
                out[chunk[0]] = self._last_month(chunk[0])
                continue
            data = self._get_json(f"/downloads/point/last-month/{','.join(chunk)}")
            for name in chunk:
                out[name] = self._downloads(data.get(name))
        return out

    def _last_month(self, package: str) -> int | None:
        try:
            return self._downloads(self._get_json(f"/downloads/point/last-month/{package}"))
        except NotFoundError:
            return None

    @staticmethod
    def _downloads(data: dict[str, Any] | None) -> int | None:
        value = (data or {}).get("downloads")
        return None if value is None else int(value)

    @staticmethod
    def _period(days: int, today: date | None) -> str:
        end = (today or date.today()) - timedelta(days=1)
        return f"{end - timedelta(days=days - 1)}:{end}"

    @staticmethod
    def _daily(data: dict[str, Any]) -> dict[str, int]:
        return {d["day"]: int(d["downloads"]) for d in data.get("downloads") or []}

    def manifest(self, package: str) -> NpmManifest:
        return NpmManifest.from_json(self._get_json(f"{REGISTRY_URL}/{quote(package, safe='@')}/latest"))
