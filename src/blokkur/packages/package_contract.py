from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any
from collections.abc import Iterable

from blokkur.core.ci_status import CIStatus
from blokkur.core.report import Report
from blokkur.packages.internal.rank_score import RankScore
from blokkur.sources.codecov_client import CodecovClient
from blokkur.sources.depsdev_client import DepsDevClient, Scorecard
from blokkur.sources.ecosystems_client import EcosystemsClient
from blokkur.sources.github_client import GitHubClient, GitHubRepo
from blokkur.sources.gitlab_client import GitLabClient, GitLabProject
from blokkur.sources.npm_client import NpmClient
from blokkur.sources.osv_client import SEVERITIES, OSVClient
from blokkur.sources.pypi_client import PyPIClient
from blokkur.sources.pypistats_client import PyPIStatsClient

SYSTEMS = ("pypi", "npm")


@dataclass
class PackageClients:
    pypi: PyPIClient
    npm: NpmClient
    stats: PyPIStatsClient
    depsdev: DepsDevClient
    github: GitHubClient
    gitlab: GitLabClient
    ecosystems: EcosystemsClient
    osv: OSVClient
    codecov: CodecovClient

    @classmethod
    def create(cls) -> PackageClients:
        return cls(
            pypi=PyPIClient(),
            npm=NpmClient(),
            stats=PyPIStatsClient(),
            depsdev=DepsDevClient(),
            github=GitHubClient(),
            gitlab=GitLabClient(),
            ecosystems=EcosystemsClient(),
            osv=OSVClient(),
            codecov=CodecovClient.from_env(),
        )

    def close(self) -> None:
        for client in vars(self).values():
            if client is not None:
                client.close()


@dataclass(frozen=True)
class PackageRef:
    system: str
    name: str

    @classmethod
    def parse(cls, text: str, default: str = "pypi") -> PackageRef:
        system, sep, name = text.partition(":")
        if not sep:
            system, name = default, text
        system = system.lower()
        if system not in SYSTEMS:
            raise ValueError(f"unknown registry {system!r}; use one of {SYSTEMS}")
        return cls(system, name)

    def __str__(self) -> str:
        return f"{self.system}:{self.name}"


@dataclass(frozen=True)
class RepoTarget:
    host: str
    name: str
    aliases: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        return f"{self.host}:{self.name.lower()}"

    @classmethod
    def of(cls, github: str | None = None, gitlab: str | None = None, aliases: Iterable[str] = ()) -> RepoTarget | None:
        if github:
            return cls("github", github, tuple(aliases))
        if gitlab:
            return cls("gitlab", gitlab)
        return None


@dataclass(frozen=True)
class DownloadHistory:
    DAYS = 180

    last_month: int
    last_90: int
    previous_90: int | None

    @classmethod
    def from_daily(cls, daily: dict[str, int]) -> DownloadHistory | None:
        if not daily:
            return None
        end = max(date.fromisoformat(d) for d in daily)

        def total(start: int, stop: int) -> int:
            return sum(daily.get((end - timedelta(days=n)).isoformat(), 0) for n in range(start, stop))

        first = min(date.fromisoformat(d) for d in daily)
        previous = total(90, 180) if (end - first).days >= 179 else None
        return cls(last_month=total(0, 30), last_90=total(0, 90), previous_90=previous or None)

    @classmethod
    def combine(cls, histories: list[DownloadHistory]) -> DownloadHistory | None:
        if not histories:
            return None
        previous = [h.previous_90 for h in histories]
        return cls(
            last_month=sum(h.last_month for h in histories),
            last_90=sum(h.last_90 for h in histories),
            previous_90=None if None in previous else sum(p for p in previous if p),
        )

    @property
    def trend(self) -> float | None:
        return round(self.last_90 / self.previous_90 - 1, 4) if self.previous_90 else None

    def to_json(self) -> list[int | None]:
        return [self.last_month, self.last_90, self.previous_90]

    @classmethod
    def from_json(cls, data: list[int | None] | None) -> DownloadHistory | None:
        return cls(int(data[0] or 0), int(data[1] or 0), data[2]) if isinstance(data, list) and len(data) == 3 else None


@dataclass
class PackageFacts:
    ref: PackageRef
    version: str | None = None
    license: str | None = None
    description: str | None = None
    published: datetime | None = None
    deprecated: bool | None = None
    deprecated_reason: str | None = None
    vulnerability_ids: list[str] | None = None
    severities: dict[str, str] = field(default_factory=dict)
    dependents: int | None = None
    dependent_repos: int | None = None
    github: str | None = None
    gitlab: str | None = None
    repo_aliases: list[str] = field(default_factory=list)

    @staticmethod
    def fields(facts: list[PackageFacts], downloads: DownloadHistory | None) -> dict[str, Any]:
        first = facts[0] if facts else None

        def total(attr: str) -> int | None:
            values = [getattr(f, attr) for f in facts if getattr(f, attr) is not None]
            return sum(values) if values else None

        vulns = [f.vulnerability_ids for f in facts if f.vulnerability_ids is not None]
        by_severity = {level: 0 for level in (*SEVERITIES, "unknown")}
        for f in facts:
            for advisory in f.vulnerability_ids or []:
                by_severity[f.severities.get(advisory, "unknown")] += 1
        return {
            "version": first.version if first else None,
            "license": next((f.license for f in facts if f.license), None),
            "description": next((f.description for f in facts if f.description), None),
            "published": first.published.isoformat() if first and first.published else None,
            "deprecated": first.deprecated if first else None,
            "deprecated_reason": first.deprecated_reason if first else None,
            "known_vulnerabilities": sum(len(v) for v in vulns) if vulns else None,
            "vulnerabilities_by_severity": {k: n for k, n in by_severity.items() if n} if vulns else None,
            "downloads_last_month": downloads.last_month if downloads else None,
            "download_trend": downloads.trend if downloads else None,
            "dependents": total("dependents"),
            "dependent_repos": total("dependent_repos"),
        }


@dataclass
class RepoSignals:
    host: str | None = None
    github: GitHubRepo | None = None
    gitlab: GitLabProject | None = None
    ci: CIStatus | None = None
    contributors: int | None = None
    scorecard: Scorecard | None = None
    coverage: float | None = None

    @property
    def name(self) -> str | None:
        return self.github.full_name if self.github else self.gitlab.path if self.gitlab else None

    @property
    def pushed_at(self) -> datetime | None:
        return self.github.pushed_at if self.github else self.gitlab.last_activity_at if self.gitlab else None

    def fields(self) -> dict[str, Any]:
        repo, card, gh = self.github or self.gitlab, self.scorecard, self.github
        return {
            "repo": self.name,
            "repo_host": self.host,
            "stars": repo.stars if repo else None,
            "forks": repo.forks if repo else None,
            "open_issues": repo.open_issues if repo else None,
            "archived": repo.archived if repo else None,
            "topics": repo.topics if repo else [],
            "last_push": self.pushed_at.isoformat() if self.pushed_at else None,
            "contributors": self.contributors,
            "latest_release": gh.latest_release if gh else None,
            "commits_last_year": gh.commits_last_year if gh else None,
            "has_ci": self.ci.has_ci if self.ci else None,
            "ci_passing_ratio": self.ci.passing_ratio if self.ci else None,
            "coverage": self.coverage,
            "scorecard": card.score if card else None,
            "scorecard_ci_tests": card.check("CI-Tests") if card else None,
            "scorecard_maintained": card.check("Maintained") if card else None,
        }


@dataclass
class PackageInsight:
    ref: PackageRef
    facts: PackageFacts
    downloads: DownloadHistory | None = None
    signals: RepoSignals | None = None
    report: Report = field(default_factory=Report)

    @property
    def rank_score(self) -> float | None:
        return RankScore(self._fields()).value

    def summary(self) -> dict[str, Any]:
        fields = self._fields()
        return {
            "name": self.ref.name,
            "registry": self.ref.system,
            **fields,
            **RankScore(fields).fields(),
            "unavailable": self.report.unavailable or None,
            "errors": self.report.errors or None,
        }

    def _fields(self) -> dict[str, Any]:
        return {**PackageFacts.fields([self.facts], self.downloads), **(self.signals or RepoSignals()).fields()}
