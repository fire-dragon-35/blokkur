from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import quote

import httpx

from blokkur.core.ci_status import CIStatus
from blokkur.core.http_client import JSONClient
from blokkur.core.timestamps import parse_time

CONCLUSIONS = {"success": "success", "failed": "failure", "canceled": "cancelled", "skipped": "skipped", "manual": None}


@dataclass(frozen=True)
class GitLabProject:
    path: str
    stars: int
    forks: int
    open_issues: int | None
    archived: bool
    topics: list[str]
    default_branch: str
    last_activity_at: datetime | None


class GitLabClient(JSONClient):
    BASE_URL = "https://gitlab.com/api/v4"
    BACKOFF = 1.0

    def __init__(self, token: str | None = None, *, transport: httpx.BaseTransport | None = None) -> None:
        token = token if token is not None else os.environ.get("GITLAB_TOKEN")
        super().__init__(headers={"PRIVATE-TOKEN": token} if token else {}, transport=transport)

    def project(self, path: str) -> GitLabProject:
        data = self._get_json(f"/projects/{quote(path, safe='')}", params={"license": "true"})
        return GitLabProject(
            path=data["path_with_namespace"],
            stars=data.get("star_count", 0),
            forks=data.get("forks_count", 0),
            open_issues=data.get("open_issues_count"),
            archived=bool(data.get("archived")),
            topics=data.get("topics") or data.get("tag_list") or [],
            default_branch=data.get("default_branch") or "main",
            last_activity_at=parse_time(data.get("last_activity_at")),
        )

    def ci_status(self, path: str, branch: str) -> CIStatus:
        data = self._get_json(
            f"/projects/{quote(path, safe='')}/pipelines",
            params={"ref": branch, "per_page": 20, "order_by": "id", "sort": "desc"},
        )
        return CIStatus([CONCLUSIONS[p["status"]] for p in data if p.get("status") in CONCLUSIONS])
