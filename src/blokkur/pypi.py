from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterator

import httpx

from blokkur._http import (
    DEFAULT_USER_AGENT,
    APIError,
    JSONClient,
    NotFoundError,
    ServerError,
)

DEFAULT_BASE_URL = "https://pypi.org"
SIMPLE_JSON = "application/vnd.pypi.simple.v1+json"

_GITHUB_RE = re.compile(r"https?://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+)", re.I)
_GITLAB_RE = re.compile(r"https?://(?:www\.)?gitlab\.com/((?:[\w.-]+/)+[\w.-]+)", re.I)


PyPIError = APIError
PyPIServerError = ServerError


def normalize_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@dataclass(frozen=True)
class ReleaseFile:
    filename: str
    url: str
    packagetype: str
    size: int
    sha256: str | None
    requires_python: str | None
    upload_time: datetime | None
    yanked: bool

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "ReleaseFile":
        return cls(
            filename=data["filename"],
            url=data["url"],
            packagetype=data.get("packagetype", ""),
            size=data.get("size", 0),
            sha256=(data.get("digests") or {}).get("sha256"),
            requires_python=data.get("requires_python"),
            upload_time=_parse_time(data.get("upload_time_iso_8601")),
            yanked=bool(data.get("yanked")),
        )


@dataclass(frozen=True)
class Vulnerability:
    id: str
    aliases: list[str]
    summary: str | None
    fixed_in: list[str]

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Vulnerability":
        return cls(
            id=data.get("id", ""),
            aliases=data.get("aliases") or [],
            summary=data.get("summary") or data.get("details"),
            fixed_in=data.get("fixed_in") or [],
        )


@dataclass(frozen=True)
class Project:
    name: str
    version: str
    summary: str | None
    license: str | None
    requires_python: str | None
    requires_dist: list[str]
    keywords: list[str]
    classifiers: list[str]
    project_urls: dict[str, str]
    home_page: str | None
    files: list[ReleaseFile]
    releases: dict[str, list[ReleaseFile]]
    vulnerabilities: list[Vulnerability]
    last_serial: int | None
    raw: dict[str, Any] = field(repr=False, compare=False)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Project":
        info = data["info"]
        keywords = info.get("keywords") or ""
        return cls(
            name=info["name"],
            version=info["version"],
            summary=info.get("summary"),
            license=info.get("license_expression") or info.get("license"),
            requires_python=info.get("requires_python"),
            requires_dist=info.get("requires_dist") or [],
            keywords=[k.strip() for k in re.split(r"[,\s]+", keywords) if k.strip()],
            classifiers=info.get("classifiers") or [],
            project_urls=info.get("project_urls") or {},
            home_page=info.get("home_page"),
            files=[ReleaseFile.from_json(f) for f in data.get("urls") or []],
            releases={
                version: [ReleaseFile.from_json(f) for f in files]
                for version, files in (data.get("releases") or {}).items()
            },
            vulnerabilities=[
                Vulnerability.from_json(v) for v in data.get("vulnerabilities") or []
            ],
            last_serial=data.get("last_serial"),
            raw=data,
        )

    @property
    def github_repo(self) -> str | None:
        candidates = list(self.project_urls.values())
        if self.home_page:
            candidates.append(self.home_page)
        for url in candidates:
            match = _GITHUB_RE.match(url or "")
            if match:
                owner, repo = match.groups()
                return f"{owner}/{repo.removesuffix('.git')}"
        return None

    @property
    def gitlab_repo(self) -> str | None:
        candidates = list(self.project_urls.values())
        if self.home_page:
            candidates.append(self.home_page)
        for url in candidates:
            match = _GITLAB_RE.match(url or "")
            if match:
                path = match.group(1).split("/-/")[0].removesuffix(".git")
                return path.rstrip("/")
        return None

    @property
    def first_release(self) -> datetime | None:
        times = [f.upload_time for files in self.releases.values() for f in files if f.upload_time]
        return min(times) if times else None

    @property
    def latest_upload(self) -> datetime | None:
        times = [f.upload_time for f in self.files if f.upload_time]
        return max(times) if times else None


class PyPIClient(JSONClient):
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

    def __enter__(self) -> "PyPIClient":
        return self

    def get_project(self, name: str) -> Project:
        data = self._get_json(f"/pypi/{normalize_name(name)}/json")
        return Project.from_json(data)

    def get_release(self, name: str, version: str) -> Project:
        data = self._get_json(f"/pypi/{normalize_name(name)}/{version}/json")
        return Project.from_json(data)

    def list_versions(self, name: str) -> list[str]:
        project = self.get_project(name)
        return [v for v, files in project.releases.items() if files]

    def exists(self, name: str) -> bool:
        try:
            self.get_project(name)
        except NotFoundError:
            return False
        return True

    def list_project_names(self) -> list[str]:
        data = self._get_json("/simple/", headers={"Accept": SIMPLE_JSON})
        return [p["name"] for p in data["projects"]]

    def iter_projects(self, names: list[str] | None = None) -> Iterator[Project]:
        for name in names if names is not None else self.list_project_names():
            try:
                yield self.get_project(name)
            except NotFoundError:
                continue
