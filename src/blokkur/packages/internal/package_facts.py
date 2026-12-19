from __future__ import annotations

from blokkur.core.http_client import APIError, NotFoundError
from blokkur.core.json_cache import JSONCache
from blokkur.core.parallel import run_each
from blokkur.core.progress import Progress, Say, say_flushed
from blokkur.core.repo_url import RepoURL
from blokkur.core.report import Report
from blokkur.packages.package_contract import PackageClients, PackageFacts, PackageRef

Reports = dict[PackageRef, Report]


def resolve_facts(
    clients: PackageClients, refs: list[PackageRef], reports: Reports, workers: int, severities: JSONCache, say: Say = say_flushed
) -> dict[PackageRef, PackageFacts]:
    refs = list(dict.fromkeys(refs))
    facts = {ref: PackageFacts(ref=ref) for ref in refs}
    run_each(lambda ref: resolve_registry_facts(clients, facts[ref], reports[ref]), refs, workers, Progress("package facts", len(refs), say))
    apply_versions(clients, facts, reports)
    apply_repo_history(clients, facts, workers, say)
    apply_usage(clients, facts, reports)
    apply_severities(clients, facts, reports, severities, workers)
    return facts


def resolve_registry_facts(clients: PackageClients, facts: PackageFacts, report: Report) -> None:
    ref = facts.ref
    if ref.system == "npm":
        manifest = report.attempt("npm", lambda: clients.npm.manifest(ref.name))
        if manifest:
            facts.version, facts.description, facts.license = manifest.version, manifest.description, manifest.license
            facts.github = RepoURL.github(manifest.repository_url)
            facts.gitlab = RepoURL.gitlab(manifest.repository_url)
        return
    package = report.attempt("depsdev", lambda: clients.depsdev.package(ref.system, ref.name))
    version = package.latest_stable() if package else None
    project = report.attempt("pypi", lambda: clients.pypi.project(ref.name, version))
    facts.version = version or (project.version if project else None)
    if project:
        facts.description, facts.license = project.summary, project.license
        facts.github, facts.gitlab = project.github_repo, project.gitlab_repo


def apply_versions(clients: PackageClients, facts: dict[PackageRef, PackageFacts], reports: Reports) -> None:
    keys = {ref: (ref.system, ref.name, f.version) for ref, f in facts.items() if f.version}
    if not keys:
        return
    try:
        versions = clients.depsdev.versions(list(keys.values()))
    except APIError as error:
        for ref in keys:
            reports[ref].fail("depsdev", error)
        return
    for ref, key in keys.items():
        if key not in versions:
            continue
        version, f = versions[key], facts[ref]
        if version is None:
            reports[ref].unavailable["depsdev"] = f"no data: deps.dev has no {ref}@{key[2]}"
            continue
        f.license = " AND ".join(version.licenses) or f.license
        f.published = version.published_at
        f.deprecated = version.is_deprecated
        f.deprecated_reason = version.deprecated_reason
        f.vulnerability_ids = list(version.advisory_ids)
        for url in version.source_urls:
            f.github = f.github or RepoURL.github(url)
            f.gitlab = f.gitlab or RepoURL.gitlab(url)


def apply_repo_history(clients: PackageClients, facts: dict[PackageRef, PackageFacts], workers: int, say: Say = say_flushed) -> None:
    """Repos get renamed; OpenSSF scans stay under the old name, which older releases still declare."""

    def sample(ref: PackageRef) -> list[tuple[str, str, str]]:
        try:
            versions = [v for v, _ in clients.depsdev.package(ref.system, ref.name).versions]
        except APIError:
            return []
        picks = {versions[i] for i in (0, len(versions) // 4, len(versions) // 2, 3 * len(versions) // 4)} if versions else set()
        return [(ref.system, ref.name, v) for v in sorted(picks)]

    refs = [r for r, f in facts.items() if f.github]
    keys = dict(zip(refs, run_each(sample, refs, workers, Progress("repo history", len(refs), say)), strict=True))
    flat = [k for ks in keys.values() for k in ks]
    if not flat:
        return
    try:
        versions = clients.depsdev.versions(flat)
    except APIError:
        return
    for ref, ks in keys.items():
        found = (RepoURL.github(u) for k in ks if (v := versions.get(k)) for u in v.source_urls)
        facts[ref].repo_aliases = [s for s in dict.fromkeys(found) if s and s.lower() != (facts[ref].github or "").lower()]


def apply_usage(clients: PackageClients, facts: dict[PackageRef, PackageFacts], reports: Reports) -> None:
    try:
        usage = clients.ecosystems.usage([(ref.system, ref.name) for ref in facts])
    except APIError as error:
        for ref in facts:
            reports[ref].fail("ecosystems", error)
        return
    for ref, f in facts.items():
        if found := usage.get(clients.ecosystems.key(ref.system, ref.name)):
            f.dependents, f.dependent_repos = found.packages, found.repos


def apply_severities(
    clients: PackageClients, facts: dict[PackageRef, PackageFacts], reports: Reports, cache: JSONCache, workers: int
) -> None:
    ids = list(dict.fromkeys(a for f in facts.values() for a in f.vulnerability_ids or []))
    failed: dict[str, APIError] = {}

    def look_up(advisory: str) -> None:
        if cache.has(advisory):
            return
        try:
            cache.set(advisory, clients.osv.severity(advisory))
        except NotFoundError:
            cache.set(advisory, "unknown")
        except APIError as error:
            failed[advisory] = error

    run_each(look_up, ids, workers)
    for ref, f in facts.items():
        f.severities = {a: cache.get(a) for a in f.vulnerability_ids or [] if cache.has(a)}
        if error := next((failed[a] for a in f.vulnerability_ids or [] if a in failed), None):
            reports[ref].fail("osv", error)
