from __future__ import annotations

from collections.abc import Callable

from blokkur.mcp.internal.inspect_servers import inspect_servers, most_downloaded
from blokkur.mcp.mcp_contract import MCPServerInsight
from blokkur.packages.package_service import PackageService
from blokkur.sources.mcp_registry_client import MCPRegistryClient

Say = Callable[[str], None]


class MCPService:
    def __init__(
        self,
        *,
        packages: PackageService | None = None,
        registry: MCPRegistryClient | None = None,
        with_ci: bool = True,
        workers: int = 8,
        cache_hours: float = 24,
    ) -> None:
        self.packages = packages or PackageService(workers=workers, cache_hours=cache_hours)
        self.registry = registry or MCPRegistryClient()
        self.with_ci = with_ci

    def close(self) -> None:
        self.registry.close()
        self.packages.close()

    def __enter__(self) -> MCPService:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def listed(self, *, search: str | None = None, hosted_only: bool = False, say: Say = lambda m: None) -> list[MCPServerInsight]:
        needle = search.lower() if search else None
        rows = [
            MCPServerInsight(server=s)
            for s in self.registry.servers()
            if (not needle or needle in f"{s.name} {s.description or ''}".lower()) and (s.hosted or not hosted_only)
        ]
        say(f"{len(rows)} servers in the official MCP Registry")
        return rows

    def inspect(self, rows: list[MCPServerInsight], say: Say = lambda m: None) -> list[MCPServerInsight]:
        return inspect_servers(self.packages, rows, with_ci=self.with_ci, say=say)

    def rank(
        self, *, search: str | None = None, limit: int | None = None, hosted_only: bool = False, say: Say = lambda m: None
    ) -> list[MCPServerInsight]:
        rows = self.listed(search=search, hosted_only=hosted_only, say=say)
        if limit is not None:
            rows = most_downloaded(self.packages, rows, limit, say)
        return sorted(self.inspect(rows, say), key=lambda r: r.rank_score or 0, reverse=True)
