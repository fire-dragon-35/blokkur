from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import quote

import httpx

from blokkur._http import DEFAULT_USER_AGENT, JSONClient
from blokkur.github import CIStatus, WorkflowRun

DEFAULT_BASE_URL = "https://gitlab.com/api/v4"

_CONCLUSION = {
    "success": "success",
    "failed": "failure",
    "canceled": "cancelled",
    "skipped": "skipped",
    "manual": None,
}


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@dataclass(frozen=True)
class GitLabProject:
    path: str
    description: str | None
    stars: int
    forks: int
    open_issues: int | None
    archived: bool
    license: str | None
    topics: list[str]
    default_branch: str
    created_at: datetime | None
    last_activity_at: datetime | None
    raw: dict[str, Any] = field(repr=False, compare=False)


class GitLabClient(JSONClient):
    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        max_retries: int = 4,
        backoff: float = 1.0,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        token = token if token is not None else os.environ.get("GITLAB_TOKEN")
        headers = {"PRIVATE-TOKEN": token} if token else {}
        super().__init__(
            base_url,
            timeout=timeout,
            max_retries=max_retries,
            backoff=backoff,
            user_agent=user_agent,
            headers=headers,
            transport=transport,
        )

    def __enter__(self) -> "GitLabClient":
        return self

    @staticmethod
    def _id(path: str) -> str:
        return quote(path, safe="")

    def get_project(self, path: str) -> GitLabProject:
        data = self._get_json(f"/projects/{self._id(path)}", params={"license": "true"})
        return GitLabProject(
            path=data["path_with_namespace"],
            description=data.get("description"),
            stars=data.get("star_count", 0),
            forks=data.get("forks_count", 0),
            open_issues=data.get("open_issues_count"),
            archived=bool(data.get("archived")),
            license=(data.get("license") or {}).get("key"),
            topics=data.get("topics") or data.get("tag_list") or [],
            default_branch=data.get("default_branch") or "main",
            created_at=_parse_time(data.get("created_at")),
            last_activity_at=_parse_time(data.get("last_activity_at")),
            raw=data,
        )

    def ci_status(self, path: str, *, branch: str | None = None, runs: int = 20) -> CIStatus:
        if branch is None:
            branch = self.get_project(path).default_branch
        data = self._get_json(
            f"/projects/{self._id(path)}/pipelines",
            params={"ref": branch, "per_page": runs, "order_by": "id", "sort": "desc"},
        )
        finished = [p for p in data if p.get("status") in _CONCLUSION]
        return CIStatus(
            repo=path,
            branch=branch,
            runs=[
                WorkflowRun(
                    name="pipeline",
                    conclusion=_CONCLUSION[p["status"]],
                    event=p.get("source", ""),
                    created_at=_parse_time(p.get("created_at")),
                    url=p.get("web_url", ""),
                )
                for p in finished
            ],
        )
