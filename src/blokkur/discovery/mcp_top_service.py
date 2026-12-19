from __future__ import annotations

import threading
import time
from collections.abc import Callable

from blokkur.core.http_client import RateLimitError
from blokkur.core.json_cache import JSONCache
from blokkur.core.parallel import run_each
from blokkur.core.progress import Progress
from blokkur.sources.ecosystems_client import EcosystemsClient
from blokkur.sources.github_client import GitHubClient
from blokkur.sources.mcp_registry_client import MCPRegistryClient, RegistryServer
from blokkur.sources.npm_client import NpmClient
from blokkur.sources.top_pypi_client import TopPyPIClient

SAVE_EVERY = 250
Say = Callable[[str], None]


class McpTopService:
    def __init__(self, workers: int = 8) -> None:
        self.registry = MCPRegistryClient()
        self.ecosystems = EcosystemsClient()
        self.npm = NpmClient()
        self.npm.max_retries = 10
        self.npm.max_wait = 120.0
        self.pypi = TopPyPIClient()
        self.github = GitHubClient()
        self.workers = workers
        self.scoped = JSONCache("npm-last-month", ttl_hours=24)
        self.fetched = 0
        self.lock = threading.Lock()

    def close(self) -> None:
        for client in (self.registry, self.ecosystems, self.npm, self.pypi, self.github):
            client.close()

    def __enter__(self) -> McpTopService:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def top(self, n: int, say: Say = lambda m: None) -> list[tuple[str, int, int]]:
        servers = list(self.registry.servers())
        say(f"{len(servers)} servers in the registry")
        downloads = self._downloads(servers, say)
        stars = self._stars(servers, say)
        rows = [(s.name, self._sum(s, downloads), stars.get(s.github_repo or "", 0)) for s in servers]
        rows.sort(key=lambda r: (r[1], r[2]), reverse=True)
        return rows[:n]

    def _downloads(self, servers: list[RegistryServer], say: Say) -> dict[tuple[str, str], int | None]:
        names = list(dict.fromkeys(i for s in servers for i in s.packages_in("npm")))
        say(f"npm downloads: {len(names)} names")
        bulk = Progress("ecosyste.ms npm bulk", len(names), say)
        counts = self.ecosystems.last_month("npm", names, bulk)
        bulk.finish()
        missing = [n for n in names if n not in counts]
        say(f"ecosyste.ms lacks {len(missing)} npm names, asking npm one by one")
        unscoped = [n for n in missing if not n.startswith("@")]
        scoped = [n for n in missing if n.startswith("@")]
        counts.update(self.npm.last_month_bulk(unscoped))
        meter = Progress("npm one by one", len(scoped), say)
        try:
            found = run_each(self._scoped_count, scoped, self.workers, meter)
        finally:
            self.scoped.save()
        meter.finish()
        counts.update(zip(scoped, found, strict=True))
        out = {("npm", n): counts[n] for n in names}
        pypi = self.pypi.last_month()
        for s in servers:
            for i in s.packages_in("pypi"):
                out[("pypi", i)] = pypi.get(i.lower())
        return out

    def _scoped_count(self, name: str) -> int | None:
        if not self.scoped.has(name):
            while True:
                try:
                    self.scoped.set(name, self.npm.last_month_bulk([name])[name])
                    with self.lock:
                        self.fetched += 1
                        if self.fetched % SAVE_EVERY == 0:
                            self.scoped.save()
                    break
                except RateLimitError:
                    time.sleep(30)
        return self.scoped.get(name)

    def _stars(self, servers: list[RegistryServer], say: Say) -> dict[str, int]:
        repos = list(dict.fromkeys(s.github_repo for s in servers if s.github_repo))
        say(f"GitHub stars for {len(repos)} repos")
        meter = Progress("github stars", len(repos), say)
        out = self.github.stars(repos, meter)
        meter.finish()
        return out

    @staticmethod
    def _sum(server: RegistryServer, downloads: dict[tuple[str, str], int | None]) -> int:
        return sum(downloads.get((kind, i)) or 0 for kind, i in server.packages if kind in ("npm", "pypi"))
