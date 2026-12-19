from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from urllib.parse import quote

from packaging.version import InvalidVersion, Version as PyVersion

from blokkur.core.http_client import JSONClient
from blokkur.core.timestamps import parse_time
from blokkur.sources.pypi_client import normalize_name

BATCH = 5000

VersionKey = tuple[str, str, str]


def _name(system: str, name: str) -> str:
    return normalize_name(name) if system == "pypi" else name


@dataclass(frozen=True)
class DepsDevPackage:
    system: str
    versions: list[tuple[str, bool]]

    def latest_stable(self) -> str | None:
        best, best_key = None, None
        for version, _ in self.versions:
            if self.system != "pypi" and "-" in version:
                continue
            try:
                key = PyVersion(version if self.system == "pypi" else version.split("+")[0])
            except InvalidVersion:
                continue
            if self.system == "pypi" and key.is_prerelease:
                continue
            if best_key is None or key > best_key:
                best, best_key = version, key
        return best or self.default_version

    @property
    def default_version(self) -> str | None:
        default = next((v for v, is_default in self.versions if is_default), None)
        return default or (self.versions[-1][0] if self.versions else None)


@dataclass(frozen=True)
class DepsDevVersion:
    published_at: datetime | None
    licenses: list[str]
    advisory_ids: list[str]
    source_urls: list[str]
    is_deprecated: bool
    deprecated_reason: str | None

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> DepsDevVersion:
        links = {link.get("label", ""): link.get("url", "") for link in data.get("links") or []}
        related = [
            p["projectKey"]["id"]
            for p in data.get("relatedProjects") or []
            if p.get("relationType", "SOURCE_REPO") == "SOURCE_REPO"
        ]
        return cls(
            published_at=parse_time(data.get("publishedAt")),
            licenses=data.get("licenses") or [],
            advisory_ids=[a["id"] for a in data.get("advisoryKeys") or []],
            source_urls=[links.get("SOURCE_REPO"), *related],
            is_deprecated=bool(data.get("isDeprecated")),
            deprecated_reason=data.get("deprecatedReason") or None,
        )


@dataclass(frozen=True)
class Scorecard:
    score: float | None
    checks: dict[str, int]

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Scorecard:
        return cls(
            score=None if data.get("overallScore") is None else float(data["overallScore"]),
            checks={c["name"].lower(): c.get("score", -1) for c in data.get("checks") or []},
        )

    def check(self, name: str) -> int | None:
        score = self.checks.get(name.lower())
        return score if score is not None and score >= 0 else None


class DepsDevClient(JSONClient):
    BASE_URL = "https://api.deps.dev"
    MAX_RETRIES = 2

    def package(self, system: str, name: str) -> DepsDevPackage:
        data = self._get_json(f"/v3/systems/{system}/packages/{quote(_name(system, name), safe='')}")
        return DepsDevPackage(
            system=system,
            versions=[(v["versionKey"]["version"], bool(v.get("isDefault"))) for v in data.get("versions") or []],
        )

    def versions(self, keys: list[VersionKey]) -> dict[VersionKey, DepsDevVersion | None]:
        out: dict[VersionKey, DepsDevVersion | None] = {}
        sent: dict[VersionKey, VersionKey] = {}
        requests = []
        for key in dict.fromkeys(keys):
            system, name, version = key
            sent[(system, _name(system, name), version)] = key
            requests.append({"versionKey": {"system": system.upper(), "name": _name(system, name), "version": version}})
            out[key] = None
        for item in self._batch("/v3alpha/versionbatch", requests):
            asked = item.get("request", {}).get("versionKey", {})
            key = sent.get((asked.get("system", "").lower(), asked.get("name"), asked.get("version")))
            data = item.get("version")
            if key and data and data.get("versionKey"):
                out[key] = DepsDevVersion.from_json(data)
        return out

    def scorecards(self, project_ids: list[str]) -> dict[str, Scorecard | None]:
        ids = list(dict.fromkeys(project_ids))
        out: dict[str, Scorecard | None] = {i: None for i in ids}
        lower = {i.lower(): i for i in ids}
        for item in self._batch("/v3alpha/projectbatch", [{"projectKey": {"id": i}} for i in ids]):
            asked = item.get("request", {}).get("projectKey", {}).get("id", "")
            card = (item.get("project") or {}).get("scorecard")
            if card:
                out[lower.get(asked.lower(), asked)] = Scorecard.from_json(card)
        return out

    def _batch(self, path: str, requests: list[dict]) -> list[dict]:
        responses: list[dict] = []
        for start in range(0, len(requests), BATCH):
            body: dict[str, Any] = {"requests": requests[start:start + BATCH]}
            while True:
                data = self._post_json(path, body)
                responses += data.get("responses") or []
                if not data.get("nextPageToken"):
                    break
                body = {**body, "pageToken": data["nextPageToken"]}
        return responses
