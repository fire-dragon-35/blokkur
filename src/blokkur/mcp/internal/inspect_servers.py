from __future__ import annotations

from collections.abc import Callable

from blokkur.core.report import Report
from blokkur.mcp.mcp_contract import MCPServerInsight
from blokkur.packages.package_contract import DownloadHistory, PackageFacts, RepoTarget
from blokkur.packages.package_service import PackageService


def inspect_servers(
    packages: PackageService, rows: list[MCPServerInsight], *, with_ci: bool, say: Callable[[str], None]
) -> list[MCPServerInsight]:
    refs = list(dict.fromkeys(ref for r in rows for ref in r.package_refs))
    reports = {ref: Report() for ref in refs}
    say(f"downloads for {len(refs)} packages")
    counts = packages.downloads(refs, reports, say)
    say(f"package facts for {len(refs)} packages")
    facts = packages.facts(refs, reports)
    targets = {id(r): repo_target(r, [facts[ref] for ref in r.package_refs]) for r in rows}
    unique = {t.key: t for t in targets.values() if t}
    repo_reports = {key: Report() for key in unique}
    say(f"repo signals for {len(unique)} repos")
    signals = packages.signals(list(unique.values()), repo_reports, with_ci=with_ci)
    for r in rows:
        for ref in r.package_refs:
            r.report.merge(reports[ref])
        r.downloads = DownloadHistory.combine([h for ref in r.package_refs if (h := counts.get(ref)) is not None])
        if t := targets[id(r)]:
            r.signals = signals[t.key]
            r.report.merge(repo_reports[t.key])
    return rows


def repo_target(row: MCPServerInsight, facts: list[PackageFacts]) -> RepoTarget | None:
    row.facts = facts
    row.declared_repos = sorted({f.github for f in facts if f.github})
    github = row.github_repo or (row.declared_repos[0] if row.declared_repos else None)
    gitlab = None if github else next((f.gitlab for f in facts if f.gitlab), None)
    return RepoTarget.of(github, gitlab, [a for f in facts for a in f.repo_aliases])


def most_downloaded(packages: PackageService, rows: list[MCPServerInsight], limit: int, say: Callable[[str], None]) -> list[MCPServerInsight]:
    refs = [ref for r in rows for ref in r.package_refs]
    counts = packages.downloads(refs, {ref: Report() for ref in refs}, say)

    def downloads(row: MCPServerInsight) -> int:
        return sum(h.last_month for ref in row.package_refs if (h := counts.get(ref)))

    return sorted(rows, key=downloads, reverse=True)[:limit]
