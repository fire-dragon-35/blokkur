from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterator
from urllib.parse import quote

import httpx

from blokkur._http import DEFAULT_USER_AGENT, JSONClient

DEFAULT_BASE_URL = "https://registry.modelcontextprotocol.io"
OFFICIAL_META = "io.modelcontextprotocol.registry/official"
_GITHUB_RE = re.compile(r"https?://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+)", re.I)


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@dataclass(frozen=True)
class MCPPackage:
    registry: str
    identifier: str
    version: str | None
    transport: str | None


@dataclass(frozen=True)
class MCPServer:
    name: str
    title: str | None
    description: str | None
    version: str
    repository: str | None
    website: str | None
    packages: list[MCPPackage]
    remotes: list[str]
    status: str | None
    published_at: datetime | None
    updated_at: datetime | None
    is_latest: bool
    raw: dict[str, Any] = field(repr=False, compare=False)

    @classmethod
    def from_json(cls, entry: dict[str, Any]) -> "MCPServer":
        server = entry.get("server", entry)
        meta = (entry.get("_meta") or {}).get(OFFICIAL_META) or {}
        repo = server.get("repository") or {}
        return cls(
            name=server["name"],
            title=server.get("title"),
            description=server.get("description"),
            version=server.get("version", ""),
            repository=repo.get("url"),
            website=server.get("websiteUrl"),
            packages=[
                MCPPackage(
                    registry=p.get("registryType", ""),
                    identifier=p.get("identifier", ""),
                    version=p.get("version"),
                    transport=(p.get("transport") or {}).get("type"),
                )
                for p in server.get("packages") or []
            ],
            remotes=[r.get("url", "") for r in server.get("remotes") or []],
            status=meta.get("status"),
            published_at=_parse_time(meta.get("publishedAt")),
            updated_at=_parse_time(meta.get("updatedAt")),
            is_latest=bool(meta.get("isLatest", True)),
            raw=entry,
        )

    @property
    def github_repo(self) -> str | None:
        match = _GITHUB_RE.match(self.repository or "")
        if not match:
            return None
        owner, repo = match.groups()
        return f"{owner}/{repo.removesuffix('.git')}"

    @property
    def npm_packages(self) -> list[str]:
        return [p.identifier for p in self.packages if p.registry == "npm"]

    @property
    def pypi_packages(self) -> list[str]:
        return [p.identifier for p in self.packages if p.registry == "pypi"]

    @property
    def is_hosted(self) -> bool:
        return bool(self.remotes)


class MCPRegistryClient(JSONClient):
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

    def __enter__(self) -> "MCPRegistryClient":
        return self

    def list_servers(
        self,
        *,
        search: str | None = None,
        cursor: str | None = None,
        limit: int = 100,
        updated_since: datetime | None = None,
        latest_only: bool = True,
    ) -> tuple[list[MCPServer], str | None]:
        params: dict[str, Any] = {"limit": limit}
        if search:
            params["search"] = search
        if cursor:
            params["cursor"] = cursor
        if updated_since:
            params["updated_since"] = updated_since.isoformat().replace("+00:00", "Z")
        if latest_only:
            params["version"] = "latest"
        data = self._get_json("/v0.1/servers", params=params)
        servers = [MCPServer.from_json(e) for e in data.get("servers") or []]
        return servers, (data.get("metadata") or {}).get("nextCursor")

    def iter_servers(
        self,
        *,
        search: str | None = None,
        updated_since: datetime | None = None,
        include_deleted: bool = False,
    ) -> Iterator[MCPServer]:
        cursor = None
        while True:
            page, cursor = self.list_servers(
                search=search, cursor=cursor, updated_since=updated_since
            )
            for server in page:
                if include_deleted or server.status != "deleted":
                    yield server
            if not cursor:
                return

    def get_server(self, name: str, version: str = "latest") -> MCPServer:
        data = self._get_json(
            f"/v0.1/servers/{quote(name, safe='')}/versions/{quote(version, safe='')}"
        )
        return MCPServer.from_json(data)

    def list_versions(self, name: str) -> list[MCPServer]:
        data = self._get_json(f"/v0.1/servers/{quote(name, safe='')}/versions")
        return [MCPServer.from_json(e) for e in data.get("servers") or []]
