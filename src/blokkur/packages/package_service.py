from __future__ import annotations

from collections.abc import Callable

from blokkur.core.json_cache import JSONCache
from blokkur.core.report import Report
from blokkur.packages.internal.download_counter import DownloadCounter
from blokkur.packages.internal.package_facts import resolve_facts
from blokkur.packages.internal.repo_signals import collect_signals
from blokkur.packages.internal.to_insight import to_insight
from blokkur.packages.package_contract import (
    DownloadHistory,
    PackageClients,
    PackageFacts,
    PackageInsight,
    PackageRef,
    RepoSignals,
    RepoTarget,
)

Say = Callable[[str], None]


class PackageService:
    def __init__(self, clients: PackageClients | None = None, *, workers: int = 8, cache_hours: float = 24) -> None:
        self.clients = clients or PackageClients.create()
        self.workers = max(1, workers)
        self.counter = DownloadCounter(self.clients, cache_hours=cache_hours, workers=self.workers)
        self.severities = JSONCache("osv-severity", ttl_hours=24 * 7)

    def close(self) -> None:
        self.counter.save()
        self.severities.save()
        self.clients.close()

    def __enter__(self) -> PackageService:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def collect(self, packages: list[str], *, say: Say = lambda m: None) -> list[PackageInsight]:
        refs = list(dict.fromkeys(PackageRef.parse(p) for p in packages))
        reports = {ref: Report() for ref in refs}
        counts = self.downloads(refs, reports, say)
        facts = self.facts(refs, reports, say)
        targets = {ref: RepoTarget.of(facts[ref].github, facts[ref].gitlab, facts[ref].repo_aliases) for ref in refs}
        repo_reports = {t.key: Report() for t in targets.values() if t}
        signals = self.signals([t for t in targets.values() if t], repo_reports, say=say)
        return [
            to_insight(ref, facts[ref], counts.get(ref), targets[ref], signals, reports[ref], repo_reports)
            for ref in refs
        ]

    def downloads(self, refs: list[PackageRef], reports: dict[PackageRef, Report], say: Say) -> dict[PackageRef, DownloadHistory | None]:
        return self.counter.count(refs, reports, say)

    def facts(self, refs: list[PackageRef], reports: dict[PackageRef, Report], say: Say = lambda m: None) -> dict[PackageRef, PackageFacts]:
        return resolve_facts(self.clients, refs, reports, self.workers, self.severities, say)

    def signals(self, targets: list[RepoTarget], reports: dict[str, Report], *, with_ci: bool = True, say: Say = lambda m: None) -> dict[str, RepoSignals]:
        return collect_signals(self.clients, targets, reports, with_ci=with_ci, workers=self.workers)

