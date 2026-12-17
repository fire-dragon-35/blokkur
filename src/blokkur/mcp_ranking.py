from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from blokkur.cache import JSONCache
from blokkur.depsdev import Scorecard
from blokkur.github import CIStatus, Repo
from blokkur.glama import GlamaClient, GlamaServer
from blokkur.insights import (
    Collector,
    PackageFacts,
    PackageRef,
    Report,
    RepoSignals,
    RepoTarget,
)
from blokkur.mcpregistry import MCPRegistryClient, MCPServer


@dataclass
class MCPServerInsight:
    glama: GlamaServer
    server: MCPServer | None = None
    facts: list[PackageFacts] = field(default_factory=list)
    signals: RepoSignals | None = None
    downloads_last_month: int | None = None
    declared_repos: list[str] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)
    unavailable: dict[str, str] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.server.name if self.server else self.glama.full_name

    @property
    def github_repo(self) -> str | None:
        return (self.server.github_repo if self.server else None) or self.glama.github_repo

    @property
    def repo_check(self) -> str:
        if not self.github_repo or not self.declared_repos:
            return "unknown"
        claimed = {x.lower() for x in (self.github_repo, self.repo.full_name if self.repo else None) if x}
        return "verified" if claimed & {d.lower() for d in self.declared_repos} else "mismatch"

    @property
    def repo(self) -> Repo | None:
        return self.signals.repo if self.signals else None

    @property
    def ci(self) -> CIStatus | None:
        return self.signals.ci if self.signals else None

    @property
    def scorecard(self) -> Scorecard | None:
        return self.signals.scorecard if self.signals else None

    @property
    def rank_score(self) -> float:
        score = (self.signals or RepoSignals()).rank_score(self.downloads_last_month, self.glama.quality_score or 0)
        return round(score * 0.3, 1) if self.repo_check == "mismatch" else score

    def summary(self) -> dict[str, object]:
        s, g = self.server, self.glama
        out: dict[str, object] = {
            "name": self.name,
            "registry": "mcp",
            **PackageFacts.fields(self.facts, self.downloads_last_month),
            **(self.signals or RepoSignals()).fields(),
        }
        out["description"] = g.description or (s.description if s else None) or out["description"]
        out["license"] = out["license"] or g.license
        out["repo"] = out["repo"] or self.github_repo
        out.update({
            "title": (s.title if s else None) or g.name,
            "server_version": s.version if s else None,
            "in_registry": s is not None,
            "hosted": (s.is_hosted if s else False) or g.hosting in ("remote-capable", "hybrid"),
            "packages": [f"{p.registry}:{p.identifier}" for p in s.packages] if s else [],
            "repo_check": self.repo_check,
            "declared_repos": self.declared_repos or None,
            **g.fields(),
            "rank_score": self.rank_score,
            "unavailable": self.unavailable or None,
            "errors": self.errors or None,
        })
        return out


class MCPRanker:
    def __init__(
        self,
        *,
        collector: Collector | None = None,
        registry: MCPRegistryClient | None = None,
        glama: GlamaClient | None = None,
        with_ci: bool = True,
        workers: int = 8,
        cache_hours: float = 24,
    ) -> None:
        self.collector = collector or Collector(workers=workers, cache_hours=cache_hours)
        self.registry = registry or MCPRegistryClient()
        self.glama = glama if glama is not None else GlamaClient()
        self.registry_cache = JSONCache("mcp-registry", ttl_hours=cache_hours)
        self.with_ci = with_ci

    def close(self) -> None:
        self.registry_cache.save()
        self.registry.close()
        self.glama.close()
        self.collector.close()

    def __enter__(self) -> "MCPRanker":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def registry_entries(self, listed: list[GlamaServer], say=lambda m: None) -> dict[str, MCPServer | None]:
        wanted = {g.github_repo.lower() for g in listed if g.github_repo}
        if any(not self.registry_cache.has(r) for r in wanted):
            found: dict[str, dict] = {}
            for i, server in enumerate(self.registry.iter_servers(), 1):
                repo = (server.github_repo or "").lower()
                if repo in wanted and (repo not in found or (server.packages and not found[repo]["packages"])):
                    found[repo] = {"raw": server.raw, "packages": bool(server.packages)}
                if i % 10000 == 0:
                    say(f"registry: {i} entries read")
            for repo in wanted:
                self.registry_cache.set(repo, found[repo]["raw"] if repo in found else None)
            self.registry_cache.save()
        out: dict[str, MCPServer | None] = {}
        for g in listed:
            raw = self.registry_cache.get(g.github_repo.lower()) if g.github_repo else None
            out[g.id] = MCPServer.from_json(raw) if raw else None
        return out

    def inspect_many(
        self, pairs: list[tuple[GlamaServer, MCPServer | None]], say=lambda m: None
    ) -> list[MCPServerInsight]:
        c = self.collector
        rows = [MCPServerInsight(glama=g, server=s) for g, s in pairs]
        refs_of = {
            id(r): ([PackageRef("npm", p) for p in r.server.npm_packages]
                    + [PackageRef("pypi", p) for p in r.server.pypi_packages]) if r.server else []
            for r in rows
        }
        refs = list(dict.fromkeys(ref for rs in refs_of.values() for ref in rs))
        reports = {ref: Report() for ref in refs}

        say(f"downloads for {len(refs)} packages")
        counts, failed = c.counter.fetch(refs, say)
        for ref, error in failed.items():
            reports[ref].errors["downloads"] = error
        say(f"package facts for {len(refs)} packages")
        facts = c.facts_many(refs, reports)

        targets = {}
        for r in rows:
            r.facts = [facts[ref] for ref in refs_of[id(r)]]
            r.declared_repos = sorted({f.github for f in r.facts if f.github})
            github = r.github_repo or (r.declared_repos[0] if r.declared_repos else None)
            gitlab = None if github else next((f.gitlab for f in r.facts if f.gitlab), None)
            targets[id(r)] = RepoTarget.of(github, gitlab)
        unique = {t.key: t for t in targets.values() if t}
        repo_reports = {key: Report() for key in unique}
        say(f"repo signals for {len(unique)} repos")
        signals = c.repo_signals_many(list(unique.values()), repo_reports, with_ci=self.with_ci)

        for r in rows:
            for ref in refs_of[id(r)]:
                r.errors.update(reports[ref].errors)
                r.unavailable.update(reports[ref].unavailable)
            values = [counts.get(ref) for ref in refs_of[id(r)]]
            values = [v for v in values if v is not None]
            r.downloads_last_month = sum(values) if values else None
            t = targets[id(r)]
            if t:
                r.signals = signals[t.key]
                r.errors.update(repo_reports[t.key].errors)
                r.unavailable.update(repo_reports[t.key].unavailable)
        return rows

    def inspect(self, glama: GlamaServer, server: MCPServer | None = None) -> MCPServerInsight:
        return self.inspect_many([(glama, server)])[0]

    def rank(
        self,
        *,
        search: str | None = None,
        limit: int | None = None,
        hosted_only: bool = False,
        progress: Callable[[str], None] | None = None,
    ) -> list[MCPServerInsight]:
        say = progress or (lambda msg: None)

        seen: dict[str, GlamaServer] = {}
        for g in self.glama.iter_servers(search):
            seen.setdefault((g.github_repo or g.full_name).lower(), g)
        listed = list(seen.values())
        say(f"{len(listed)} servers from Glama")

        matched = self.registry_entries(listed, say)
        pairs = [(g, matched[g.id]) for g in listed]
        say(f"{sum(e is not None for _, e in pairs)} of them in the official registry")
        if hosted_only:
            pairs = [(g, e) for g, e in pairs
                     if (e and e.is_hosted) or g.hosting in ("remote-capable", "hybrid")]
        if limit is not None:
            refs = [PackageRef(sys_, p) for _, e in pairs if e
                    for sys_, ps in (("npm", e.npm_packages), ("pypi", e.pypi_packages)) for p in ps]
            counts, _ = self.collector.counter.fetch(refs, say)

            def dls(e: MCPServer | None) -> int:
                if not e:
                    return -1
                return sum(counts.get(PackageRef("npm", p)) or 0 for p in e.npm_packages) + sum(
                    counts.get(PackageRef("pypi", p)) or 0 for p in e.pypi_packages)

            pairs = sorted(pairs, key=lambda p: dls(p[1]), reverse=True)[:limit]

        rows = self.inspect_many(pairs, say)
        return sorted(rows, key=lambda r: r.rank_score, reverse=True)
