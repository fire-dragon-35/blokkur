from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from blokkur.core.report import Report
from blokkur.packages.internal.rank_score import PENALTY, SERVER_ADOPTION, RankScore
from blokkur.packages.package_contract import DownloadHistory, PackageFacts, PackageRef, RepoSignals
from blokkur.sources.mcp_registry_client import RegistryServer


@dataclass
class MCPServerInsight:
    STORED: ClassVar[tuple[str, ...]] = (
        "name", "registry", "repo_check", "deprecated", "repo", "archived", "last_push", "published",
        "commits_last_year", "contributors", "scorecard", "scorecard_maintained", "scorecard_ci_tests",
        "ci_passing_ratio", "coverage", "known_vulnerabilities", "vulnerabilities_by_severity",
        "downloads_last_month", "stars", "download_trend",
    )
    server: RegistryServer | None = None
    facts: list[PackageFacts] = field(default_factory=list)
    signals: RepoSignals | None = None
    downloads: DownloadHistory | None = None
    declared_repos: list[str] = field(default_factory=list)
    report: Report = field(default_factory=Report)

    @property
    def name(self) -> str:
        return self.server.name

    @property
    def package_refs(self) -> list[PackageRef]:
        if not self.server:
            return []
        return [PackageRef(system, p) for system in ("npm", "pypi") for p in self.server.packages_in(system)]

    @property
    def remote(self) -> bool:
        return bool(self.server and self.server.hosted)

    @property
    def github_repo(self) -> str | None:
        return self.server.github_repo if self.server else None

    @property
    def repo_check(self) -> str:
        if not self.github_repo or not self.declared_repos:
            return "unknown"
        found = self.signals.github.full_name if self.signals and self.signals.github else None
        claimed = {x.lower() for x in (self.github_repo, found) if x}
        return "verified" if claimed & {d.lower() for d in self.declared_repos} else "mismatch"

    @property
    def rank_score(self) -> float | None:
        return self._scores(self._fields())["raw_score"]

    def _fields(self) -> dict[str, object]:
        return {**PackageFacts.fields(self.facts, self.downloads), **(self.signals or RepoSignals()).fields()}

    def _scores(self, fields: dict[str, object]) -> dict[str, float | None]:
        return self.score(fields, self.repo_check)

    @staticmethod
    def score(fields: dict[str, object], repo_check: str) -> dict[str, float | None]:
        scores = RankScore(fields, profile=SERVER_ADOPTION).fields()
        if repo_check == "mismatch" and scores["raw_score"] is not None:
            scores["raw_score"] = round(scores["raw_score"] * PENALTY, 1)
        return scores

    def summary(self) -> dict[str, object]:
        s = self.server
        out: dict[str, object] = {"name": self.name, "registry": "mcp", **self._fields()}
        out["description"] = (s.description if s else None) or out["description"]
        out["repo"] = out["repo"] or self.github_repo
        out.update({
            "title": s.title if s else None,
            "server_version": s.version if s else None,
            "in_registry": s is not None,
            "hosted": self.remote,
            "hosting": "remote" if self.remote else "local",
            "env_vars": (s.env_vars if s else None) or None,
            "packages": [f"{kind}:{identifier}" for kind, identifier in s.packages] if s else [],
            "repo_check": self.repo_check,
            "declared_repos": self.declared_repos or None,
            **self._scores(out),
            "unavailable": self.report.unavailable or None,
            "errors": self.report.errors or None,
        })
        return out
