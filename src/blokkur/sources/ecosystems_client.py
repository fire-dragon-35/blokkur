from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

from blokkur.core.http_client import JSONClient
from blokkur.core.progress import Progress
from blokkur.sources.pypi_client import normalize_name

BULK = 100
SYSTEMS = ("npm", "pypi")
REGISTRY_HOSTS = {"npm": "npmjs.org", "pypi": "pypi.org"}

PackageKey = tuple[str, str]


@dataclass(frozen=True)
class Usage:
    packages: int | None
    repos: int | None


class EcosystemsClient(JSONClient):
    BASE_URL = "https://packages.ecosyste.ms/api/v1"
    TIMEOUT = 60.0
    MAX_RETRIES = 3

    @staticmethod
    def key(system: str, name: str) -> PackageKey:
        return system, normalize_name(name) if system == "pypi" else name

    def usage(self, packages: list[PackageKey]) -> dict[PackageKey, Usage]:
        wanted = list(dict.fromkeys(self.key(s, n) for s, n in packages if s in SYSTEMS))
        out: dict[PackageKey, Usage] = {}
        for start in range(0, len(wanted), BULK):
            purls = [f"pkg:{s}/{quote(n, safe='/')}" for s, n in wanted[start:start + BULK]]
            for row in self._post_json("/packages/bulk_lookup", {"purls": purls}) or []:
                out[self.key(row["ecosystem"], row["name"])] = Usage(
                    packages=row.get("dependent_packages_count"), repos=row.get("dependent_repos_count")
                )
        return out

    def last_month(self, system: str, names: list[str], progress: Progress | None = None) -> dict[str, int]:
        wanted = list(dict.fromkeys(names))
        out: dict[str, int] = {}
        for start in range(0, len(wanted), BULK):
            chunk = wanted[start:start + BULK]
            purls = [f"pkg:{system}/{quote(n, safe='/')}" for n in chunk]
            for row in self._post_json("/packages/bulk_lookup", {"purls": purls}) or []:
                if row.get("downloads") is not None and row.get("downloads_period") == "last-month":
                    out[row["name"]] = int(row["downloads"])
            if progress:
                progress.tick(len(chunk))
        return out

    def top_packages(self, registry: str, n: int) -> list[str]:
        host = REGISTRY_HOSTS[registry]
        names: list[str] = []
        page = 1
        while len(names) < n:
            rows = self._get_json(
                f"/registries/{host}/packages",
                params={"sort": "downloads", "order": "desc", "per_page": BULK, "page": page},
            )
            if not rows:
                break
            names += [row["name"] for row in rows]
            page += 1
        return names[:n]
