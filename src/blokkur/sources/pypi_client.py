from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from blokkur.core.http_client import JSONClient
from blokkur.core.repo_url import RepoURL


def normalize_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


@dataclass(frozen=True)
class PyPIProject:
    version: str
    summary: str | None
    license: str | None
    project_urls: dict[str, str]
    home_page: str | None

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> PyPIProject:
        info = data["info"]
        return cls(
            version=info["version"],
            summary=info.get("summary"),
            license=info.get("license_expression") or info.get("license"),
            project_urls=info.get("project_urls") or {},
            home_page=info.get("home_page"),
        )

    @property
    def github_repo(self) -> str | None:
        return RepoURL.first_github(RepoURL.ranked(self.project_urls, [self.home_page]))

    @property
    def gitlab_repo(self) -> str | None:
        return RepoURL.first_gitlab(RepoURL.ranked(self.project_urls, [self.home_page]))


class PyPIClient(JSONClient):
    BASE_URL = "https://pypi.org"
    TIMEOUT = 15.0
    MAX_RETRIES = 2

    def project(self, name: str, version: str | None = None) -> PyPIProject:
        path = f"/pypi/{normalize_name(name)}/{version}/json" if version else f"/pypi/{normalize_name(name)}/json"
        return PyPIProject.from_json(self._get_json(path))
