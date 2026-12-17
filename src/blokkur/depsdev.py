from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterator
from urllib.parse import quote

import httpx

from blokkur._http import DEFAULT_USER_AGENT, JSONClient
from blokkur.pypi import normalize_name

DEFAULT_BASE_URL = "https://api.deps.dev"
SYSTEMS = frozenset({"pypi", "npm", "go", "cargo", "maven", "nuget", "rubygems"})


def _enc(value: str) -> str:
    return quote(value, safe="")


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _system(system: str) -> str:
    s = system.lower()
    if s not in SYSTEMS:
        raise ValueError(f"unknown deps.dev system {system!r}; use one of {sorted(SYSTEMS)}")
    return s


def _name(system: str, name: str) -> str:
    return normalize_name(name) if system == "pypi" else name


@dataclass(frozen=True)
class PackageVersion:
    version: str
    published_at: datetime | None
    is_default: bool
    is_deprecated: bool


@dataclass(frozen=True)
class Package:
    system: str
    name: str
    versions: list[PackageVersion]

    def latest_stable(self) -> str | None:
        from packaging.version import InvalidVersion, Version as PV

        best, best_key = None, None
        for v in self.versions:
            if self.system == "pypi":
                try:
                    key = PV(v.version)
                except InvalidVersion:
                    continue
                if key.is_prerelease:
                    continue
            else:
                if "-" in v.version:
                    continue
                try:
                    key = PV(v.version.split("+")[0])
                except InvalidVersion:
                    continue
            if best_key is None or key > best_key:
                best, best_key = v.version, key
        return best or self.default_version

    def previous(self, version: str) -> str | None:
        dated = sorted((v for v in self.versions if v.published_at), key=lambda v: v.published_at)
        names = [v.version for v in dated]
        if version not in names:
            return None
        i = names.index(version)
        return names[i - 1] if i > 0 else None

    @property
    def default_version(self) -> str | None:
        for v in self.versions:
            if v.is_default:
                return v.version
        return self.versions[-1].version if self.versions else None


@dataclass(frozen=True)
class Version:
    system: str
    name: str
    version: str
    published_at: datetime | None
    licenses: list[str]
    advisory_ids: list[str]
    links: dict[str, str]
    related_projects: list[str]
    is_deprecated: bool
    deprecated_reason: str | None
    raw: dict[str, Any] = field(repr=False, compare=False)

    @classmethod
    def from_json(cls, system: str, data: dict[str, Any]) -> "Version":
        return cls(
            system=system,
            name=data["versionKey"]["name"],
            version=data["versionKey"]["version"],
            published_at=_parse_time(data.get("publishedAt")),
            licenses=data.get("licenses") or [],
            advisory_ids=[a["id"] for a in data.get("advisoryKeys") or []],
            links={l.get("label", ""): l.get("url", "") for l in data.get("links") or []},
            related_projects=[
                p["projectKey"]["id"]
                for p in data.get("relatedProjects") or []
                if p.get("relationType", "SOURCE_REPO") == "SOURCE_REPO"
            ],
            is_deprecated=bool(data.get("isDeprecated")),
            deprecated_reason=data.get("deprecatedReason") or None,
            raw=data,
        )


@dataclass(frozen=True)
class Dependents:
    total: int
    direct: int
    indirect: int


@dataclass(frozen=True)
class Dependencies:
    direct: list[str]
    indirect: list[str]

    @property
    def count(self) -> int:
        return len(self.direct) + len(self.indirect)


@dataclass(frozen=True)
class Check:
    name: str
    score: int
    reason: str


@dataclass(frozen=True)
class Scorecard:
    repo: str
    score: float
    date: datetime | None
    checks: list[Check]
    raw: dict[str, Any] = field(repr=False, compare=False)

    @classmethod
    def from_json(cls, repo: str, data: dict[str, Any]) -> "Scorecard":
        raw_date = data.get("date")
        return cls(
            repo=repo,
            score=float(data.get("overallScore") or 0),
            date=datetime.fromisoformat(raw_date.replace("Z", "+00:00")) if raw_date else None,
            checks=[
                Check(name=c["name"], score=c.get("score", -1), reason=c.get("reason", ""))
                for c in data.get("checks") or []
            ],
            raw=data,
        )

    def check(self, name: str) -> int | None:
        for c in self.checks:
            if c.name.lower() == name.lower():
                return c.score if c.score >= 0 else None
        return None


@dataclass(frozen=True)
class DepsDevProject:
    id: str
    stars: int | None
    forks: int | None
    open_issues: int | None
    license: str | None
    description: str | None
    scorecard: Scorecard | None
    fuzz_line_coverage: float | None
    raw: dict[str, Any] = field(repr=False, compare=False)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "DepsDevProject":
        fuzz = data.get("ossFuzz") or {}
        lines, covered = fuzz.get("lineCount"), fuzz.get("lineCoverCount")
        card = data.get("scorecard") or None
        pid = data["projectKey"]["id"]
        return cls(
            id=pid,
            stars=data.get("starsCount"),
            forks=data.get("forksCount"),
            open_issues=data.get("openIssuesCount"),
            license=data.get("license"),
            description=data.get("description"),
            scorecard=Scorecard.from_json(pid.split("/", 1)[-1], card) if card else None,
            fuzz_line_coverage=(covered / lines) if lines and covered is not None else None,
            raw=data,
        )


class DepsDevClient(JSONClient):
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        *,
        timeout: float = 30.0,
        max_retries: int = 4,
        backoff: float = 0.5,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        super().__init__(
            base_url,
            timeout=timeout,
            max_retries=max_retries,
            backoff=backoff,
            user_agent=user_agent,
            transport=transport,
        )

    def __enter__(self) -> "DepsDevClient":
        return self

    def _pkg_path(self, api: str, system: str, name: str) -> str:
        s = _system(system)
        return f"/{api}/systems/{s}/packages/{_enc(_name(s, name))}"

    def get_package(self, system: str, name: str) -> Package:
        data = self._get_json(self._pkg_path("v3", system, name))
        return Package(
            system=_system(system),
            name=data["packageKey"]["name"],
            versions=[
                PackageVersion(
                    version=v["versionKey"]["version"],
                    published_at=_parse_time(v.get("publishedAt")),
                    is_default=bool(v.get("isDefault")),
                    is_deprecated=bool(v.get("isDeprecated")),
                )
                for v in data.get("versions") or []
            ],
        )

    def get_version(self, system: str, name: str, version: str) -> Version:
        path = f"{self._pkg_path('v3', system, name)}/versions/{_enc(version)}"
        return Version.from_json(_system(system), self._get_json(path))

    def get_version_batch(
        self, keys: list[tuple[str, str, str]]
    ) -> dict[tuple[str, str, str], Version | None]:
        out: dict[tuple[str, str, str], Version | None] = {}
        sent: dict[tuple[str, str, str], tuple[str, str, str]] = {}
        requests = []
        for key in dict.fromkeys(keys):
            system, name, version = key
            s = _system(system)
            sent[(s, _name(s, name), version)] = key
            requests.append({"versionKey": {"system": s.upper(), "name": _name(s, name), "version": version}})
            out[key] = None
        for chunk in _chunks(requests, BATCH_MAX):
            for item in self._batch("/v3alpha/versionbatch", chunk):
                req = item.get("request", {}).get("versionKey", {})
                key = sent.get((req.get("system", "").lower(), req.get("name"), req.get("version")))
                data = item.get("version")
                if key and data and data.get("versionKey"):
                    out[key] = Version.from_json(_system(key[0]), data)
        return out

    def get_project_batch(self, project_ids: list[str]) -> dict[str, "DepsDevProject | None"]:
        ids = list(dict.fromkeys(project_ids))
        out: dict[str, DepsDevProject | None] = {i: None for i in ids}
        lower = {i.lower(): i for i in ids}
        for chunk in _chunks([{"projectKey": {"id": i}} for i in ids], BATCH_MAX):
            for item in self._batch("/v3alpha/projectbatch", chunk):
                asked = item.get("request", {}).get("projectKey", {}).get("id", "")
                data = item.get("project")
                if data and data.get("projectKey"):
                    out[lower.get(asked.lower(), asked)] = DepsDevProject.from_json(data)
        return out

    def _batch(self, path: str, requests: list[dict]) -> list[dict]:
        body: dict[str, Any] = {"requests": requests}
        responses: list[dict] = []
        while True:
            data = self._post_json(path, body)
            responses += data.get("responses") or []
            token = data.get("nextPageToken")
            if not token:
                return responses
            body = {"requests": requests, "pageToken": token}

    def get_dependencies(self, system: str, name: str, version: str) -> Dependencies:
        path = f"{self._pkg_path('v3alpha', system, name)}/versions/{_enc(version)}:dependencies"
        data = self._get_json(path)
        direct, indirect = [], []
        for node in data.get("nodes") or []:
            key = node["versionKey"]
            label = f"{key['name']}@{key['version']}"
            if node.get("relation") == "DIRECT":
                direct.append(label)
            elif node.get("relation") == "INDIRECT":
                indirect.append(label)
        return Dependencies(direct=direct, indirect=indirect)

    def get_dependents(self, system: str, name: str, version: str) -> Dependents:
        path = f"{self._pkg_path('v3alpha', system, name)}/versions/{_enc(version)}:dependents"
        data = self._get_json(path)
        return Dependents(
            total=data.get("dependentCount", 0),
            direct=data.get("directDependentCount", 0),
            indirect=data.get("indirectDependentCount", 0),
        )

    def get_project(self, project_id: str) -> DepsDevProject:
        return DepsDevProject.from_json(self._get_json(f"/v3/projects/{_enc(project_id)}"))


BATCH_MAX = 5000


def _chunks(items: list, size: int) -> Iterator[list]:
    for start in range(0, len(items), size):
        yield items[start:start + size]
