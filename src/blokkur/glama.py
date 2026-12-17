from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterator
from urllib.parse import quote

import httpx

from blokkur._http import DEFAULT_USER_AGENT, JSONClient
from blokkur.npm import github_slug

DEFAULT_BASE_URL = "https://glama.ai/api/mcp/v1"
SEARCH_CAP = 1000


@dataclass(frozen=True)
class GlamaTool:
    name: str
    description: str | None
    input_schema: dict[str, Any] = field(repr=False, compare=False)


@dataclass(frozen=True)
class GlamaServer:
    id: str
    name: str
    namespace: str
    slug: str
    description: str
    url: str
    quality_score: float | None
    attributes: list[str]
    repository: str | None
    license: str | None
    tools: list[GlamaTool]
    env_vars: list[str]
    required_env_vars: list[str]
    deprecated_at: datetime | None
    replaced_by: str | None
    raw: dict[str, Any] = field(repr=False, compare=False)

    @property
    def full_name(self) -> str:
        return f"{self.namespace}/{self.slug}"

    @property
    def github_repo(self) -> str | None:
        return github_slug(self.repository)

    @property
    def official(self) -> bool:
        return "author:official" in self.attributes

    @property
    def hosting(self) -> str | None:
        return next((a.split(":", 1)[1] for a in self.attributes if a.startswith("hosting:")), None)

    def fields(self) -> dict[str, object]:
        return {
            "tools": [
                {
                    "name": t.name,
                    "description": t.description,
                    "inputs": sorted((t.input_schema.get("properties") or {}).keys()),
                }
                for t in self.tools
            ],
            "tool_count": len(self.tools),
            "tool_quality": self.quality_score,
            "hosting": self.hosting,
            "official": self.official,
            "env_vars": self.env_vars or None,
            "glama_deprecated": bool(self.deprecated_at),
            "glama_url": self.url,
        }

    @classmethod
    def from_json(cls, d: dict[str, Any]) -> "GlamaServer":
        env = d.get("environmentVariablesJsonSchema") or {}
        repl = d.get("replacementServer")
        dep = d.get("deprecatedAt")
        return cls(
            id=d["id"],
            name=d.get("name") or "",
            namespace=d.get("namespace") or "",
            slug=d.get("slug") or "",
            description=d.get("description") or "",
            url=d.get("url") or "",
            quality_score=d.get("qualityScore"),
            attributes=list(d.get("attributes") or []),
            repository=(d.get("repository") or {}).get("url"),
            license=(d.get("spdxLicense") or {}).get("name"),
            tools=[
                GlamaTool(t.get("name") or "", t.get("description"), t.get("inputSchema") or {})
                for t in d.get("tools") or []
            ],
            env_vars=sorted((env.get("properties") or {}).keys()),
            required_env_vars=list(env.get("required") or []),
            deprecated_at=datetime.fromisoformat(dep.replace("Z", "+00:00")) if dep else None,
            replaced_by=f"{repl['namespace']}/{repl['slug']}" if repl else None,
            raw=d,
        )


class GlamaClient(JSONClient):
    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        max_retries: int = 2,
        backoff: float = 1.0,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("GLAMA_API_KEY")
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        super().__init__(
            base_url,
            timeout=timeout,
            max_retries=max_retries,
            backoff=backoff,
            user_agent=user_agent,
            headers=headers,
            transport=transport,
        )

    def __enter__(self) -> "GlamaClient":
        return self

    def get_server(self, namespace: str, slug: str) -> GlamaServer:
        data = self._get_json(f"/servers/{quote(namespace, safe='')}/{quote(slug, safe='')}")
        return GlamaServer.from_json(data)

    def for_repo(self, full_name: str) -> GlamaServer:
        owner, name = full_name.split("/", 1)
        return self.get_server(owner, name)

    def iter_servers(self, query: str | None = None, page_size: int = 100) -> Iterator[GlamaServer]:
        if not self.api_key:
            raise ValueError("Glama needs an API key: set GLAMA_API_KEY")
        params: dict[str, Any] = {"first": max(1, min(page_size, 100))}
        if query:
            params.update(query=query, sort="search-relevance:desc")
        while True:
            data = self._get_json("/servers", params=params)
            for item in data.get("servers") or []:
                yield GlamaServer.from_json(item)
            page = data.get("pageInfo") or {}
            if not page.get("hasNextPage") or not page.get("endCursor"):
                return
            params["after"] = page["endCursor"]
