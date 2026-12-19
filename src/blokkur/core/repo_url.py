from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

_GITHUB = re.compile(r"github\.com[/:]([\w.-]+)/([\w.-]+)", re.I)
_GITLAB = re.compile(r"gitlab\.com[/:]((?:[\w.-]+/)+[\w.-]+)", re.I)
_NOT_OWNERS = {
    "about", "apps", "collections", "customer-stories", "enterprise", "events", "explore", "features",
    "github", "login", "marketplace", "notifications", "orgs", "pricing", "pulls", "issues", "search",
    "security", "settings", "site", "sponsors", "topics", "trending", "users",
}
_NOT_GROUPS = {"explore", "help", "users", "groups", "dashboard"}
_SOURCE_KEYS = ("source", "repository", "code", "github", "gitlab", "git", "homepage", "home")
_SKIP_KEYS = ("fund", "sponsor", "donat", "tidelift", "patreon", "opencollective")


class RepoURL:
    @staticmethod
    def github(url: str | None) -> str | None:
        if not url:
            return None
        if url.startswith("github:"):
            url = "github.com/" + url[len("github:"):]
        match = _GITHUB.search(url)
        if not match or match.group(1).lower() in _NOT_OWNERS:
            return None
        return f"{match.group(1)}/{match.group(2).removesuffix('.git')}"

    @staticmethod
    def gitlab(url: str | None) -> str | None:
        match = _GITLAB.search(url or "")
        if not match:
            return None
        path = match.group(1).split("/-/")[0].removesuffix(".git").rstrip("/")
        return None if path.split("/", 1)[0].lower() in _NOT_GROUPS else path

    @staticmethod
    def ranked(project_urls: Mapping[str, str], extra: Iterable[str | None] = ()) -> list[str]:
        def rank(key: str) -> int:
            name = key.lower().replace(" ", "")
            return next((i for i, word in enumerate(_SOURCE_KEYS) if word in name), len(_SOURCE_KEYS))

        kept = [(key, url) for key, url in project_urls.items() if not any(w in key.lower() for w in _SKIP_KEYS)]
        return [url for _, url in sorted(kept, key=lambda item: rank(item[0]))] + [u for u in extra if u]

    @classmethod
    def first_github(cls, urls: Iterable[str | None]) -> str | None:
        return next((slug for url in urls if (slug := cls.github(url))), None)

    @classmethod
    def first_gitlab(cls, urls: Iterable[str | None]) -> str | None:
        return next((slug for url in urls if (slug := cls.gitlab(url))), None)
