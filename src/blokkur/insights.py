from __future__ import annotations

import math
import os
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

from blokkur._http import APIError, NotFoundError
from blokkur.codecov import CodecovClient, Coverage
from blokkur.depsdev import DepsDevClient, Scorecard
from blokkur.downloads import DownloadCounter
from blokkur.github import CIStatus, GitHubClient, Release, Repo, RepoSnapshot
from blokkur.gitlab import GitLabClient, GitLabProject
from blokkur.npm import NpmClient, github_slug, repository_url
from blokkur.pypi import PyPIClient
from blokkur.pypistats import PyPIStatsClient

SYSTEMS = ("pypi", "npm")
_GITLAB_RE = re.compile(r"gitlab\.com[/:]((?:[\w.-]+/)+[\w.-]+)", re.I)


@dataclass(frozen=True)
class PackageRef:
    system: str
    name: str

    @classmethod
    def parse(cls, text: str, default: str = "pypi") -> "PackageRef":
        system, sep, name = text.partition(":")
        if not sep:
            system, name = default, text
        system = system.lower()
        if system not in SYSTEMS:
            raise ValueError(f"unknown registry {system!r}; use one of {SYSTEMS}")
        return cls(system, name)

    def __str__(self) -> str:
        return f"{self.system}:{self.name}"


def gitlab_slug(url: str | None) -> str | None:
    match = _GITLAB_RE.search(url or "")
    if not match:
        return None
    return match.group(1).split("/-/")[0].removesuffix(".git").rstrip("/")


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
    dependents: int | None = None
    dependents_direct: int | None = None
    github: str | None = None
    gitlab: str | None = None

    @staticmethod
    def fields(facts: list["PackageFacts"], downloads: int | None) -> dict[str, Any]:
        first = facts[0] if facts else None

        def total(attr: str) -> int | None:
            values = [getattr(f, attr) for f in facts if getattr(f, attr) is not None]
            return sum(values) if values else None

        vulns = [f.vulnerability_ids for f in facts if f.vulnerability_ids is not None]
        return {
            "version": first.version if first else None,
            "license": next((f.license for f in facts if f.license), None),
            "description": next((f.description for f in facts if f.description), None),
            "published": first.published.isoformat() if first and first.published else None,
            "deprecated": first.deprecated if first else None,
            "deprecated_reason": first.deprecated_reason if first else None,
            "known_vulnerabilities": sum(len(v) for v in vulns) if vulns else None,
            "downloads_last_month": downloads,
            "dependents": total("dependents"),
            "dependents_direct": total("dependents_direct"),
        }


@dataclass
class RepoSignals:
    host: str | None = None
    repo: Repo | None = None
    gitlab: GitLabProject | None = None
    ci: CIStatus | None = None
    contributors: int | None = None
    latest_release: Release | None = None
    commits_last_year: int | None = None
    scorecard: Scorecard | None = None
    coverage: Coverage | None = None

    def rank_score(self, downloads: int | None, tool_quality: float | None = None) -> float:
        repo = self.repo or self.gitlab
        stars = repo.stars if repo else 0
        popularity = min(math.log10(stars + 1) / 5, 1) * 0.5 + min(math.log10((downloads or 0) + 1) / 7, 1) * 0.5
        security = self.scorecard.score / 10 if self.scorecard else 0
        ci = self.ci.passing_ratio if self.ci and self.ci.passing_ratio is not None else 0
        pushed = (self.repo.pushed_at if self.repo else None) or (self.gitlab.last_activity_at if self.gitlab else None)
        fresh = 0.0
        if pushed and not (repo and repo.archived):
            fresh = max(0.0, 1 - (datetime.now(timezone.utc) - pushed).days / 365)
        if tool_quality is None:
            score = 0.5 * popularity + 0.2 * security + 0.1 * ci + 0.2 * fresh
        else:
            score = 0.4 * popularity + 0.2 * security + 0.1 * ci + 0.2 * fresh + 0.1 * tool_quality / 5
        return round(100 * score, 1)

    def fields(self) -> dict[str, Any]:
        gh, gl = self.repo, self.gitlab
        host = gh or gl
        pushed = (gh.pushed_at if gh else None) or (gl.last_activity_at if gl else None)
        card = self.scorecard
        return {
            "repo": gh.full_name if gh else gl.path if gl else None,
            "repo_host": self.host,
            "stars": host.stars if host else None,
            "forks": host.forks if host else None,
            "open_issues": host.open_issues if host else None,
            "archived": host.archived if host else None,
            "last_push": pushed.isoformat() if pushed else None,
            "contributors": self.contributors,
            "latest_release": self.latest_release.tag if self.latest_release else None,
            "commits_last_year": self.commits_last_year,
            "has_ci": self.ci.has_ci if self.ci else None,
            "ci_passing_ratio": self.ci.passing_ratio if self.ci else None,
            "coverage": self.coverage.coverage if self.coverage else None,
            "scorecard": card.score if card else None,
            "scorecard_ci_tests": card.check("CI-Tests") if card else None,
            "scorecard_maintained": card.check("Maintained") if card else None,
        }


@dataclass
class PackageInsight:
    ref: PackageRef
    facts: PackageFacts | None = None
    downloads: int | None = None
    signals: RepoSignals | None = None
    errors: dict[str, str] = field(default_factory=dict)
    unavailable: dict[str, str] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.ref.name

    def summary(self) -> dict[str, Any]:
        return {
            "name": self.ref.name,
            "registry": self.ref.system,
            **PackageFacts.fields([self.facts] if self.facts else [], self.downloads),
            **(self.signals or RepoSignals()).fields(),
            "rank_score": self.rank_score,
            "unavailable": self.unavailable or None,
            "errors": self.errors or None,
        }

    @property
    def rank_score(self) -> float:
        return (self.signals or RepoSignals()).rank_score(self.downloads)


@dataclass
class Report:
    errors: dict[str, str] = field(default_factory=dict)
    unavailable: dict[str, str] = field(default_factory=dict)

    def attempt(self, source: str, fn: Callable[[], Any]) -> Any:
        try:
            return fn()
        except APIError as error:
            self.fail(source, error)
            return None

    def fail(self, source: str, error: Exception) -> None:
        if isinstance(error, NotFoundError):
            self.unavailable[source] = f"no data: {error}"
        else:
            self.errors[source] = f"{type(error).__name__}: {error}"


@dataclass(frozen=True)
class RepoTarget:
    host: str
    name: str

    @property
    def key(self) -> str:
        return f"{self.host}:{self.name.lower()}"

    @classmethod
    def of(cls, github: str | None = None, gitlab: str | None = None) -> "RepoTarget | None":
        if github:
            return cls("github", github)
        if gitlab:
            return cls("gitlab", gitlab)
        return None


class Collector:
    def __init__(
        self,
        *,
        pypi: PyPIClient | None = None,
        npm: NpmClient | None = None,
        stats: PyPIStatsClient | None = None,
        depsdev: DepsDevClient | None = None,
        github: GitHubClient | None = None,
        gitlab: GitLabClient | None = None,
        codecov: CodecovClient | None = None,
        counter: DownloadCounter | None = None,
        workers: int = 8,
        cache_hours: float = 24,
        now: datetime | None = None,
    ) -> None:
        self.now = now
        self.pypi = pypi or PyPIClient(timeout=15, max_retries=2)
        self.depsdev = depsdev or DepsDevClient(timeout=30, max_retries=2)
        self.github = github or GitHubClient()
        self.gitlab = gitlab or GitLabClient()
        if codecov is None and os.environ.get("CODECOV_TOKEN"):
            codecov = CodecovClient()
        self.codecov = codecov
        self.workers = max(1, workers)
        self.counter = counter or DownloadCounter(
            npm=npm, stats=stats, cache_hours=cache_hours, workers=self.workers
        )
        self.npm = self.counter.npm

    def close(self) -> None:
        self.counter.close()
        for client in (self.pypi, self.depsdev, self.github, self.gitlab, self.codecov):
            if client is not None:
                client.close()

    def __enter__(self) -> "Collector":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _each(self, fn: Callable[[Any], Any], items: list) -> list:
        if len(items) <= 1:
            return [fn(i) for i in items]
        with ThreadPoolExecutor(max_workers=min(self.workers, len(items))) as pool:
            return list(pool.map(fn, items))


    def facts_many(self, refs: list[PackageRef], reports: dict[PackageRef, Report]) -> dict[PackageRef, PackageFacts]:
        refs = list(dict.fromkeys(refs))
        facts = {ref: PackageFacts(ref=ref) for ref in refs}
        packages: dict[PackageRef, Any] = {}

        def resolve(ref: PackageRef) -> None:
            f, attempt = facts[ref], reports[ref].attempt
            if ref.system == "npm":
                manifest = attempt("npm", lambda: self.npm.manifest(ref.name))
                if manifest:
                    f.version = manifest.get("version")
                    f.description = manifest.get("description")
                    lic = manifest.get("license")
                    f.license = lic if isinstance(lic, str) else None
                    url = repository_url(manifest)
                    f.github, f.gitlab = github_slug(url), gitlab_slug(url)
                return
            pkg = packages[ref] = attempt("depsdev", lambda: self.depsdev.get_package(ref.system, ref.name))
            f.version = pkg.latest_stable() if pkg else None
            if f.version:
                v = f.version
                project = attempt("pypi", lambda: self.pypi.get_release(ref.name, v))
            else:
                project = attempt("pypi", lambda: self.pypi.get_project(ref.name))
                f.version = project.version if project else None
            if project:
                f.description = project.summary
                f.license = project.license
                f.github, f.gitlab = project.github_repo, project.gitlab_repo

        self._each(resolve, refs)

        keys = {ref: (ref.system, ref.name, facts[ref].version) for ref in refs if facts[ref].version}
        try:
            versions = self.depsdev.get_version_batch(list(keys.values())) if keys else {}
        except APIError as error:
            versions = {}
            for ref in keys:
                reports[ref].fail("depsdev", error)
        for ref, key in keys.items():
            if key not in versions:
                continue
            ver, f = versions[key], facts[ref]
            if ver is None:
                reports[ref].unavailable["depsdev"] = f"no data: deps.dev has no {ref}@{key[2]}"
                continue
            f.license = " AND ".join(ver.licenses) or f.license
            f.published = ver.published_at
            f.deprecated = ver.is_deprecated
            f.deprecated_reason = ver.deprecated_reason
            f.vulnerability_ids = list(ver.advisory_ids)
            for url in [ver.links.get("SOURCE_REPO"), *ver.related_projects]:
                f.github = f.github or github_slug(url)
                f.gitlab = f.gitlab or gitlab_slug(url)

        self._each(
            lambda ref: self._dependents(ref, facts[ref].version, packages.get(ref), facts[ref], reports[ref]),
            list(keys),
        )
        return facts

    def _dependents(self, ref: PackageRef, version: str, pkg, facts: PackageFacts, report: Report) -> None:
        system, name = ref.system, ref.name
        try:
            deps = self.depsdev.get_dependents(system, name, version)
        except NotFoundError as error:
            if pkg is None:
                pkg = report.attempt("depsdev", lambda: self.depsdev.get_package(system, name))
            earlier = pkg.previous(version) if pkg else None
            if earlier:
                deps = report.attempt("depsdev_dependents", lambda: self.depsdev.get_dependents(system, name, earlier))
            else:
                deps = None
                report.fail("depsdev_dependents", error)
        except APIError as error:
            deps = None
            report.fail("depsdev_dependents", error)
        if deps:
            facts.dependents, facts.dependents_direct = deps.total, deps.direct


    def repo_signals_many(
        self, targets: list[RepoTarget], reports: dict[str, Report], *, with_ci: bool = True
    ) -> dict[str, RepoSignals]:
        targets = list({t.key: t for t in targets}.values())
        signals = {t.key: RepoSignals() for t in targets}
        github = [t for t in targets if t.host == "github"]
        gitlab = [t for t in targets if t.host == "gitlab"]

        found = self._github_snapshots(github, reports)
        for t in github:
            snap = found.get(t.key)
            if snap:
                sig = signals[t.key]
                sig.host, sig.repo = "github", snap.repo
                sig.latest_release, sig.commits_last_year = snap.latest_release, snap.commits_last_year

        def github_rest(t: RepoTarget) -> None:
            sig, attempt = signals[t.key], reports[t.key].attempt
            full, branch = sig.repo.full_name, sig.repo.default_branch
            if with_ci:
                sig.ci = attempt("github_ci", lambda: self.github.ci_status(full, branch=branch))
            sig.contributors = attempt("github_contributors", lambda: self.github.contributor_count(full))
            if self.codecov is not None:
                sig.coverage = attempt("codecov", lambda: self.codecov.get_coverage(full))

        def gitlab_one(t: RepoTarget) -> None:
            sig, attempt = signals[t.key], reports[t.key].attempt
            g = sig.gitlab = attempt("gitlab", lambda: self.gitlab.get_project(t.name))
            if g:
                sig.host = "gitlab"
                if with_ci:
                    sig.ci = attempt("gitlab_ci", lambda: self.gitlab.ci_status(g.path, branch=g.default_branch))

        self._each(github_rest, [t for t in github if signals[t.key].repo])
        self._each(gitlab_one, gitlab)
        self._scorecards(targets, signals, reports)
        return signals

    def _github_snapshots(self, targets: list[RepoTarget], reports: dict[str, Report]) -> dict[str, RepoSnapshot]:
        out: dict[str, RepoSnapshot] = {}
        if not targets:
            return out
        if self.github.has_token:
            try:
                batch = self.github.repos_batch([t.name for t in targets], now=self.now)
            except APIError as error:
                for t in targets:
                    reports[t.key].fail("github", error)
                return out
            for t in targets:
                value = batch.get(t.name)
                if isinstance(value, APIError):
                    reports[t.key].fail("github", value)
                elif value is None:
                    reports[t.key].unavailable["github"] = f"no data: no GitHub repo {t.name}"
                else:
                    out[t.key] = value
            return out

        def rest(t: RepoTarget) -> None:
            attempt = reports[t.key].attempt
            repo = attempt("github", lambda: self.github.get_repo(t.name))
            if repo:
                release = attempt("github_releases", lambda: self.github.latest_release(repo.full_name))
                activity = attempt("github_activity", lambda: self.github.commit_activity(repo.full_name))
                out[t.key] = RepoSnapshot(repo, release, activity.last_year if activity else None)

        self._each(rest, targets)
        return out

    def _scorecards(self, targets: list[RepoTarget], signals: dict[str, RepoSignals], reports: dict[str, Report]) -> None:
        wanted: dict[str, list[str]] = {}
        for t in targets:
            sig = signals[t.key]
            current = sig.repo.full_name if sig.repo else sig.gitlab.path if sig.gitlab else None
            if current is None:
                continue
            host = "github.com" if t.host == "github" else "gitlab.com"
            wanted[t.key] = list(dict.fromkeys(f"{host}/{n}" for n in (current, t.name)))
        if not wanted:
            return
        try:
            projects = self.depsdev.get_project_batch([i for ids in wanted.values() for i in ids])
        except APIError as error:
            for key in wanted:
                reports[key].fail("scorecard", error)
            return
        for key, ids in wanted.items():
            card = next((p.scorecard for i in ids if (p := projects.get(i)) and p.scorecard), None)
            if card:
                signals[key].scorecard = card
            else:
                reports[key].unavailable["scorecard"] = "no data: not scanned by OpenSSF Scorecard"


    def collect_many(
        self, packages: list[str | PackageRef], *, with_ci: bool = True, say: Callable[[str], None] = lambda m: None
    ) -> list[PackageInsight]:
        refs = list(dict.fromkeys(p if isinstance(p, PackageRef) else PackageRef.parse(p) for p in packages))
        reports = {ref: Report() for ref in refs}

        counts, failed = self.counter.fetch(refs, say)
        for ref, error in failed.items():
            reports[ref].errors["downloads"] = error
        facts = self.facts_many(refs, reports)

        targets = {ref: RepoTarget.of(facts[ref].github, facts[ref].gitlab) for ref in refs}
        repo_reports = {t.key: Report() for t in targets.values() if t}
        signals = self.repo_signals_many([t for t in targets.values() if t], repo_reports, with_ci=with_ci)

        out = []
        for ref in refs:
            f, t, report = facts[ref], targets[ref], reports[ref]
            insight = PackageInsight(ref=ref, facts=f, downloads=counts.get(ref))
            insight.errors, insight.unavailable = dict(report.errors), dict(report.unavailable)
            if t:
                insight.signals = signals[t.key]
                insight.errors.update(repo_reports[t.key].errors)
                insight.unavailable.update(repo_reports[t.key].unavailable)
            elif f.version or f.description:
                insight.errors["repo"] = "the package declares no GitHub or GitLab repository"
            out.append(insight)
        return out

    def collect(self, package: str | PackageRef, *, with_ci: bool = True) -> PackageInsight:
        return self.collect_many([package], with_ci=with_ci)[0]
