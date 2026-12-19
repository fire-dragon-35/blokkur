from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, UTC
from typing import Any

import httpx

from blokkur.core.ci_status import CIStatus
from blokkur.core.progress import Progress
from blokkur.core.http_client import APIError, JSONClient
from blokkur.core.timestamps import parse_time

GRAPHQL_BATCH = 40
STARS_BATCH = 50
LAST_PAGE = re.compile(r'[?&]page=(\d+)>; rel="last"')
REPO_FIELDS = """
  nameWithOwner stargazerCount forkCount isArchived pushedAt
  issues(states: OPEN) { totalCount }
  pullRequests(states: OPEN) { totalCount }
  repositoryTopics(first: 20) { nodes { topic { name } } }
  latestRelease { tagName }
  defaultBranchRef { name target { ... on Commit { history(since: $since) { totalCount } } } }
"""


@dataclass(frozen=True)
class GitHubRepo:
    full_name: str
    stars: int
    forks: int
    open_issues: int
    archived: bool
    topics: list[str]
    default_branch: str
    pushed_at: datetime | None
    latest_release: str | None
    commits_last_year: int | None

    @classmethod
    def from_graphql(cls, data: dict[str, Any]) -> GitHubRepo:
        branch = data.get("defaultBranchRef") or {}
        history = (branch.get("target") or {}).get("history")
        return cls(
            full_name=data["nameWithOwner"],
            stars=data.get("stargazerCount", 0),
            forks=data.get("forkCount", 0),
            open_issues=(data.get("issues") or {}).get("totalCount", 0)
            + (data.get("pullRequests") or {}).get("totalCount", 0),
            archived=bool(data.get("isArchived")),
            topics=[n["topic"]["name"] for n in (data.get("repositoryTopics") or {}).get("nodes") or []],
            default_branch=branch.get("name") or "main",
            pushed_at=parse_time(data.get("pushedAt")),
            latest_release=(data.get("latestRelease") or {}).get("tagName"),
            commits_last_year=history.get("totalCount") if history else None,
        )


class GitHubClient(JSONClient):
    BASE_URL = "https://api.github.com"
    BACKOFF = 1.0
    MAX_WAIT = 3700.0

    def __init__(self, token: str | None = None, *, transport: httpx.BaseTransport | None = None) -> None:
        token = token if token is not None else os.environ.get("GITHUB_TOKEN")
        if not token:
            raise ValueError("set GITHUB_TOKEN: GitHub's GraphQL API needs a token")
        super().__init__(
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Authorization": f"Bearer {token}",
            },
            transport=transport,
        )

    def _is_rate_limited(self, response: httpx.Response) -> bool:
        return response.status_code == 429 or (
            response.status_code == 403 and response.headers.get("x-ratelimit-remaining") == "0"
        )

    def _wait_seconds(self, response: httpx.Response) -> float | None:
        reset = response.headers.get("x-ratelimit-reset")
        if response.headers.get("x-ratelimit-remaining") == "0" and reset:
            try:
                return min(max(0.0, float(reset) - time.time()) + 1, self.max_wait)
            except ValueError:
                pass
        return super()._wait_seconds(response)

    def repos(self, full_names: list[str], *, now: datetime | None = None) -> dict[str, GitHubRepo | APIError | None]:
        names = list(dict.fromkeys(full_names))
        since = ((now or datetime.now(UTC)) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
        out: dict[str, GitHubRepo | APIError | None] = {}
        for start in range(0, len(names), GRAPHQL_BATCH):
            chunk = names[start:start + GRAPHQL_BATCH]
            parts = []
            for i, name in enumerate(chunk):
                owner, repo = name.split("/", 1)
                parts.append(f"r{i}: repository(owner: {json.dumps(owner)}, name: {json.dumps(repo)}) {{{REPO_FIELDS}}}")
            query = "query($since: GitTimestamp!) {\n" + "\n".join(parts) + "\n}"
            result = self._post_json("/graphql", {"query": query, "variables": {"since": since}})
            data = result.get("data") or {}
            errors = {e["path"][0]: e for e in result.get("errors") or [] if e.get("path")}
            if not data:
                first = (result.get("errors") or [{}])[0]
                raise APIError(f"GitHub GraphQL: {first.get('message', 'no data')}")
            for i, name in enumerate(chunk):
                node, error = data.get(f"r{i}"), errors.get(f"r{i}")
                if node:
                    out[name] = GitHubRepo.from_graphql(node)
                elif error is None or error.get("type") == "NOT_FOUND":
                    out[name] = None
                else:
                    out[name] = APIError(f"GitHub GraphQL: {error.get('message')}")
        return out

    def stars(self, full_names: list[str], progress: Progress | None = None) -> dict[str, int]:
        names = list(dict.fromkeys(full_names))
        out: dict[str, int] = {}
        for start in range(0, len(names), STARS_BATCH):
            chunk = names[start:start + STARS_BATCH]
            parts = []
            for i, name in enumerate(chunk):
                owner, repo = name.split("/", 1)
                parts.append(f"r{i}: repository(owner: {json.dumps(owner)}, name: {json.dumps(repo)}) {{ stargazerCount }}")
            data = self._post_json("/graphql", {"query": "query {\n" + "\n".join(parts) + "\n}"}).get("data") or {}
            for i, name in enumerate(chunk):
                out[name] = (data.get(f"r{i}") or {}).get("stargazerCount", 0)
            if progress:
                progress.tick(len(chunk))
        return out

    def ci_status(self, full_name: str, branch: str) -> CIStatus:
        data = self._get_json(
            f"/repos/{full_name}/actions/runs",
            params={"branch": branch, "status": "completed", "per_page": 20},
        )
        return CIStatus([r.get("conclusion") for r in data.get("workflow_runs") or []])

    def contributor_count(self, full_name: str) -> int:
        response = self._request("GET", f"/repos/{full_name}/contributors", params={"per_page": 1, "anon": "true"})
        if response.status_code == 204:
            return 0
        match = LAST_PAGE.search(response.headers.get("link", ""))
        return int(match.group(1)) if match else len(response.json() or [])
