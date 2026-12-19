from __future__ import annotations

from blokkur.core.report import Report
from blokkur.packages.package_contract import PackageFacts, PackageInsight, PackageRef, RepoSignals, RepoTarget


def to_insight(
    ref: PackageRef,
    facts: PackageFacts,
    downloads: int | None,
    target: RepoTarget | None,
    signals: dict[str, RepoSignals],
    report: Report,
    repo_reports: dict[str, Report],
) -> PackageInsight:
    insight = PackageInsight(ref=ref, facts=facts, downloads=downloads, report=report)
    if target:
        insight.signals = signals[target.key]
        report.merge(repo_reports[target.key])
    elif facts.version or facts.description:
        report.errors["repo"] = "the package declares no GitHub or GitLab repository"
    return insight
