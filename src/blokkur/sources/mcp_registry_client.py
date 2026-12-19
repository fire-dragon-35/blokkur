from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from collections.abc import Iterator

from blokkur.core.http_client import JSONClient
from blokkur.core.repo_url import RepoURL

OFFICIAL_META = "io.modelcontextprotocol.registry/official"


@dataclass(frozen=True)
class RegistryServer:
    name: str
    title: str | None
    description: str | None
    version: str
    repository: str | None
    packages: list[tuple[str, str]]
    hosted: bool
    env_vars: list[str]
    deleted: bool
    raw: dict[str, Any]

    @classmethod
    def from_json(cls, entry: dict[str, Any]) -> RegistryServer:
        server = entry.get("server", entry)
        meta = (entry.get("_meta") or {}).get(OFFICIAL_META) or {}
        return cls(
            name=server["name"],
            title=server.get("title"),
            description=server.get("description"),
            version=server.get("version", ""),
            repository=(server.get("repository") or {}).get("url"),
            packages=[(p.get("registryType", ""), p.get("identifier", "")) for p in server.get("packages") or []],
            hosted=bool(server.get("remotes")),
            env_vars=sorted({
                v["name"]
                for p in server.get("packages") or []
                for v in p.get("environmentVariables") or []
                if v.get("isRequired") and v.get("name")
            }),
            deleted=meta.get("status") == "deleted",
            raw=entry,
        )

    @property
    def github_repo(self) -> str | None:
        return RepoURL.github(self.repository)

    def packages_in(self, registry: str) -> list[str]:
        return [identifier for kind, identifier in self.packages if kind == registry]


class MCPRegistryClient(JSONClient):
    BASE_URL = "https://registry.modelcontextprotocol.io"

    def servers(self) -> Iterator[RegistryServer]:
        params: dict[str, Any] = {"limit": 100, "version": "latest"}
        while True:
            data = self._get_json("/v0.1/servers", params=params)
            for entry in data.get("servers") or []:
                server = RegistryServer.from_json(entry)
                if not server.deleted:
                    yield server
            cursor = (data.get("metadata") or {}).get("nextCursor")
            if not cursor:
                return
            params["cursor"] = cursor
