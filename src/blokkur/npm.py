from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import quote
from datetime import date

import httpx

from blokkur._http import DEFAULT_USER_AGENT, JSONClient, NotFoundError

DEFAULT_BASE_URL = "https://api.npmjs.org"
REGISTRY_URL = "https://registry.npmjs.org"
_GITHUB_RE = re.compile(r"github\.com[/:]([\w.-]+)/([\w.-]+)", re.I)


def github_slug(url: str | None) -> str | None:
    if not url:
        return None
    if url.startswith("github:"):
        url = "github.com/" + url[len("github:"):]
    match = _GITHUB_RE.search(url)
    if not match:
        return None
    owner, repo = match.groups()
    return f"{owner}/{repo.removesuffix('.git')}"


@dataclass(frozen=True)
class NpmDailyDownloads:
    date: date
    downloads: int


def repository_url(manifest: dict) -> str | None:
    repo = manifest.get("repository")
    if isinstance(repo, dict):
        repo = repo.get("url")
    if not repo and isinstance(manifest.get("bugs"), dict):
        repo = manifest["bugs"].get("url")
    return repo or manifest.get("homepage")


class NpmClient(JSONClient):
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        *,
        timeout: float = 30.0,
        max_retries: int = 4,
        backoff: float = 0.5,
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

    def __enter__(self) -> "NpmClient":
        return self

    def downloads(self, package: str, period: str = "last-month") -> int:
        data = self._get_json(f"/downloads/point/{period}/{package}")
        return int(data.get("downloads", 0))

    def downloads_bulk(self, packages: list[str], period: str = "last-month") -> dict[str, int | None]:
        scoped = [p for p in packages if p.startswith("@")]
        if scoped:
            raise ValueError(f"bulk queries do not support scoped packages: {scoped[:3]}")
        out: dict[str, int | None] = {}
        unique = list(dict.fromkeys(packages))
        for start in range(0, len(unique), 128):
            chunk = unique[start:start + 128]
            if len(chunk) == 1:
                try:
                    out[chunk[0]] = self.downloads(chunk[0], period)
                except NotFoundError:
                    out[chunk[0]] = None
                continue
            data = self._get_json(f"/downloads/point/{period}/{','.join(chunk)}")
            for name in chunk:
                entry = data.get(name)
                out[name] = int(entry["downloads"]) if entry else None
        return out

    def manifest(self, package: str) -> dict:
        name = quote(package, safe="@")
        return self._get_json(f"{REGISTRY_URL}/{name}/latest")

    def repository(self, package: str) -> str | None:
        return repository_url(self.manifest(package))

    def daily(self, package: str, period: str = "last-month") -> list[NpmDailyDownloads]:
        data = self._get_json(f"/downloads/range/{period}/{package}")
        return [
            NpmDailyDownloads(date=date.fromisoformat(d["day"]), downloads=d["downloads"])
            for d in data.get("downloads") or []
        ]
