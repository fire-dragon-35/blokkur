from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from blokkur._http import DEFAULT_USER_AGENT, APIError, JSONClient, NotFoundError

DEFAULT_BASE_URL = "https://api.github.com"


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@dataclass(frozen=True)
class Repo:
    full_name: str
    description: str | None
    stars: int
    forks: int
    watchers: int
    open_issues: int
    archived: bool
    license: str | None
    topics: list[str]
    default_branch: str
    created_at: datetime | None
    pushed_at: datetime | None
    raw: dict[str, Any] = field(repr=False, compare=False)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Repo":
        return cls(
            full_name=data["full_name"],
            description=data.get("description"),
            stars=data.get("stargazers_count", 0),
            forks=data.get("forks_count", 0),
            watchers=data.get("subscribers_count", 0),
            open_issues=data.get("open_issues_count", 0),
            archived=bool(data.get("archived")),
            license=(data.get("license") or {}).get("spdx_id"),
            topics=data.get("topics") or [],
            default_branch=data.get("default_branch", "main"),
            created_at=_parse_time(data.get("created_at")),
            pushed_at=_parse_time(data.get("pushed_at")),
            raw=data,
        )


@dataclass(frozen=True)
class WorkflowRun:
    name: str
    conclusion: str | None
    event: str
    created_at: datetime | None
    url: str


@dataclass(frozen=True)
class CIStatus:
    repo: str
    branch: str
    runs: list[WorkflowRun]

    @property
    def has_ci(self) -> bool:
        return bool(self.runs)

    @property
    def passing_ratio(self) -> float | None:
        decided = [r for r in self.runs if r.conclusion in ("success", "failure")]
        if not decided:
            return None
        return sum(r.conclusion == "success" for r in decided) / len(decided)

    @property
    def latest_conclusion(self) -> str | None:
        return self.runs[0].conclusion if self.runs else None


@dataclass(frozen=True)
class Release:
    tag: str
    name: str | None
    published_at: datetime | None
    prerelease: bool


@dataclass(frozen=True)
class CommitActivity:
    weekly: list[int]

    @property
    def last_year(self) -> int:
        return sum(self.weekly)

    @property
    def last_quarter(self) -> int:
        return sum(self.weekly[-13:])

    @property
    def active_weeks(self) -> int:
        return sum(1 for w in self.weekly if w)


@dataclass(frozen=True)
class RepoSnapshot:
    repo: Repo
    latest_release: Release | None
    commits_last_year: int | None

    @classmethod
    def from_graphql(cls, d: dict[str, Any]) -> "RepoSnapshot":
        branch = d.get("defaultBranchRef") or {}
        history = (branch.get("target") or {}).get("history")
        rel = d.get("latestRelease")
        repo = Repo(
            full_name=d["nameWithOwner"],
            description=d.get("description"),
            stars=d.get("stargazerCount", 0),
            forks=d.get("forkCount", 0),
            watchers=(d.get("watchers") or {}).get("totalCount", 0),
            open_issues=(d.get("issues") or {}).get("totalCount", 0)
            + (d.get("pullRequests") or {}).get("totalCount", 0),
            archived=bool(d.get("isArchived")),
            license=(d.get("licenseInfo") or {}).get("spdxId"),
            topics=[n["topic"]["name"] for n in (d.get("repositoryTopics") or {}).get("nodes") or []],
            default_branch=branch.get("name") or "main",
            created_at=_parse_time(d.get("createdAt")),
            pushed_at=_parse_time(d.get("pushedAt")),
            raw=d,
        )
        release = Release(
            tag=rel.get("tagName", ""), name=rel.get("name"),
            published_at=_parse_time(rel.get("publishedAt")), prerelease=bool(rel.get("isPrerelease")),
        ) if rel else None
        return cls(repo, release, history.get("totalCount") if history else None)


GRAPHQL_BATCH = 40

_REPO_FIELDS = """
  nameWithOwner description stargazerCount forkCount isArchived createdAt pushedAt
  watchers { totalCount }
  issues(states: OPEN) { totalCount }
  pullRequests(states: OPEN) { totalCount }
  licenseInfo { spdxId }
  repositoryTopics(first: 20) { nodes { topic { name } } }
  latestRelease { tagName name publishedAt isPrerelease }
  defaultBranchRef { name target { ... on Commit { history(since: $since) { totalCount } } } }
"""


_LAST_PAGE = re.compile(r'[?&]page=(\d+)>; rel="last"')


class GitHubClient(JSONClient):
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
        token = token if token is not None else os.environ.get("GITHUB_TOKEN")
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        super().__init__(
            base_url,
            timeout=timeout,
            max_retries=max_retries,
            backoff=backoff,
            user_agent=user_agent,
            headers=headers,
            transport=transport,
        )
        self.max_wait = 3700.0

    def __enter__(self) -> "GitHubClient":
        return self

    def _is_rate_limited(self, response: httpx.Response) -> bool:
        if response.status_code == 429:
            return True
        return (
            response.status_code == 403
            and response.headers.get("x-ratelimit-remaining") == "0"
        )

    def _wait_seconds(self, response: httpx.Response) -> float | None:
        reset = response.headers.get("x-ratelimit-reset")
        if response.headers.get("x-ratelimit-remaining") == "0" and reset:
            try:
                return min(max(0.0, float(reset) - time.time()) + 1, self.max_wait)
            except ValueError:
                pass
        return super()._wait_seconds(response)

    def get_repo(self, full_name: str) -> Repo:
        return Repo.from_json(self._get_json(f"/repos/{full_name}"))

    def ci_status(
        self, full_name: str, *, branch: str | None = None, runs: int = 20
    ) -> CIStatus:
        if branch is None:
            branch = self.get_repo(full_name).default_branch
        data = self._get_json(
            f"/repos/{full_name}/actions/runs",
            params={"branch": branch, "status": "completed", "per_page": runs},
        )
        return CIStatus(
            repo=full_name,
            branch=branch,
            runs=[
                WorkflowRun(
                    name=r.get("name") or "",
                    conclusion=r.get("conclusion"),
                    event=r.get("event", ""),
                    created_at=_parse_time(r.get("created_at")),
                    url=r.get("html_url", ""),
                )
                for r in data.get("workflow_runs") or []
            ],
        )

    def contributor_count(self, full_name: str) -> int:
        response = self._request(
            "GET", f"/repos/{full_name}/contributors", params={"per_page": 1, "anon": "true"}
        )
        match = _LAST_PAGE.search(response.headers.get("link", ""))
        if match:
            return int(match.group(1))
        return len(response.json() or [])

    def releases(self, full_name: str, *, limit: int = 10) -> list[Release]:
        data = self._get_json(f"/repos/{full_name}/releases", params={"per_page": limit})
        return [
            Release(
                tag=r.get("tag_name", ""),
                name=r.get("name"),
                published_at=_parse_time(r.get("published_at")),
                prerelease=bool(r.get("prerelease")),
            )
            for r in data
            if not r.get("draft")
        ]

    def latest_release(self, full_name: str) -> Release | None:
        try:
            r = self._get_json(f"/repos/{full_name}/releases/latest")
        except NotFoundError:
            return None
        return Release(
            tag=r.get("tag_name", ""),
            name=r.get("name"),
            published_at=_parse_time(r.get("published_at")),
            prerelease=bool(r.get("prerelease")),
        )

    def commit_activity(self, full_name: str, *, tries: int = 3, wait: float = 2.0) -> CommitActivity | None:
        for attempt in range(tries):
            response = self._request("GET", f"/repos/{full_name}/stats/commit_activity")
            if response.status_code != 202 and response.content:
                return CommitActivity(weekly=[w.get("total", 0) for w in response.json() or []])
            if attempt < tries - 1:
                time.sleep(wait)
        return None

    @property
    def has_token(self) -> bool:
        return "authorization" in self._http.headers

    def graphql(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._post_json("/graphql", {"query": query, "variables": variables or {}})

    def repos_batch(
        self, full_names: list[str], *, now: datetime | None = None
    ) -> dict[str, RepoSnapshot | APIError | None]:
        if not self.has_token:
            raise ValueError("GitHub GraphQL needs a token: set GITHUB_TOKEN")
        names = list(dict.fromkeys(full_names))
        since = ((now or datetime.now(timezone.utc)) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
        out: dict[str, RepoSnapshot | APIError | None] = {}
        for start in range(0, len(names), GRAPHQL_BATCH):
            chunk = names[start:start + GRAPHQL_BATCH]
            parts = []
            for i, name in enumerate(chunk):
                owner, repo = name.split("/", 1)
                parts.append(f"r{i}: repository(owner: {json.dumps(owner)}, name: {json.dumps(repo)}) {{{_REPO_FIELDS}}}")
            query = "query($since: GitTimestamp!) {\n" + "\n".join(parts) + "\n}"
            result = self.graphql(query, {"since": since})
            data = result.get("data") or {}
            errors = {e["path"][0]: e for e in result.get("errors") or [] if e.get("path")}
            if not data:
                first = (result.get("errors") or [{}])[0]
                raise APIError(f"GitHub GraphQL: {first.get('message', 'no data')}")
            for i, name in enumerate(chunk):
                node, error = data.get(f"r{i}"), errors.get(f"r{i}")
                if node:
                    out[name] = RepoSnapshot.from_graphql(node)
                elif error is None or error.get("type") == "NOT_FOUND":
                    out[name] = None
                else:
                    out[name] = APIError(f"GitHub GraphQL: {error.get('message')}")
        return out

    def rate_limit(self) -> dict[str, int]:
        core = self._get_json("/rate_limit")["resources"]["core"]
        return {"limit": core["limit"], "remaining": core["remaining"], "reset": core["reset"]}
