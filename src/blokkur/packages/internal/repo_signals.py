from __future__ import annotations

from datetime import datetime

from blokkur.core.http_client import APIError
from blokkur.core.parallel import run_each
from blokkur.core.progress import Progress, Say, say_flushed
from blokkur.core.report import Report
from blokkur.packages.package_contract import PackageClients, RepoSignals, RepoTarget

Reports = dict[str, Report]


def collect_signals(
    clients: PackageClients,
    targets: list[RepoTarget],
    reports: Reports,
    *,
    with_ci: bool,
    workers: int,
    now: datetime | None = None,
    say: Say = say_flushed,
) -> dict[str, RepoSignals]:
    targets = list({t.key: t for t in targets}.values())
    signals = {t.key: RepoSignals() for t in targets}
    github = [t for t in targets if t.host == "github"]
    apply_github_repos(clients, github, signals, reports, now)
    run_each(
        lambda t: apply_github_details(clients, signals[t.key], reports[t.key], with_ci),
        [t for t in github if signals[t.key].github],
        workers,
        Progress("repo signals", sum(1 for t in github if signals[t.key].github), say),
    )
    run_each(
        lambda t: apply_gitlab(clients, t, signals[t.key], reports[t.key], with_ci),
        [t for t in targets if t.host == "gitlab"],
        workers,
    )
    apply_scorecards(clients, targets, signals, reports)
    return signals


def apply_github_repos(
    clients: PackageClients, targets: list[RepoTarget], signals: dict[str, RepoSignals], reports: Reports, now: datetime | None
) -> None:
    if not targets:
        return
    try:
        found = clients.github.repos([t.name for t in targets], now=now)
    except APIError as error:
        for t in targets:
            reports[t.key].fail("github", error)
        return
    for t in targets:
        value = found.get(t.name)
        if isinstance(value, APIError):
            reports[t.key].fail("github", value)
        elif value is None:
            reports[t.key].unavailable["github"] = f"no data: no GitHub repo {t.name}"
        else:
            signals[t.key].host, signals[t.key].github = "github", value


def apply_github_details(clients: PackageClients, signals: RepoSignals, report: Report, with_ci: bool) -> None:
    repo = signals.github
    if with_ci:
        signals.ci = report.attempt("github_ci", lambda: clients.github.ci_status(repo.full_name, repo.default_branch))
    signals.contributors = report.attempt("github_contributors", lambda: clients.github.contributor_count(repo.full_name))
    signals.coverage = report.attempt("codecov", lambda: clients.codecov.coverage(repo.full_name))


def apply_gitlab(clients: PackageClients, target: RepoTarget, signals: RepoSignals, report: Report, with_ci: bool) -> None:
    project = signals.gitlab = report.attempt("gitlab", lambda: clients.gitlab.project(target.name))
    if project:
        signals.host = "gitlab"
        if with_ci:
            signals.ci = report.attempt("gitlab_ci", lambda: clients.gitlab.ci_status(project.path, project.default_branch))


def apply_scorecards(clients: PackageClients, targets: list[RepoTarget], signals: dict[str, RepoSignals], reports: Reports) -> None:
    wanted: dict[str, list[str]] = {}
    for t in targets:
        current = signals[t.key].name
        if current is None:
            continue
        host = "github.com" if t.host == "github" else "gitlab.com"
        wanted[t.key] = list(dict.fromkeys(f"{host}/{n}" for n in (current, t.name, *t.aliases)))
    if not wanted:
        return
    try:
        cards = clients.depsdev.scorecards([i for ids in wanted.values() for i in ids])
    except APIError as error:
        for key in wanted:
            reports[key].fail("scorecard", error)
        return
    for key, ids in wanted.items():
        card = next((c for i in ids if (c := cards.get(i))), None)
        if card:
            signals[key].scorecard = card
        else:
            reports[key].unavailable["scorecard"] = "no data: not scanned by OpenSSF Scorecard"
