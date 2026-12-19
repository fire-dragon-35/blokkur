from __future__ import annotations

from blokkur.core.http_client import JSONClient
from blokkur.sources.pypi_client import normalize_name


class PyPIStatsClient(JSONClient):
    BASE_URL = "https://pypistats.org/api"
    TIMEOUT = 15.0
    MAX_RETRIES = 1
    BACKOFF = 1.0
    MAX_WAIT = 5.0

    def history(self, name: str) -> dict[str, int]:
        rows = self._get_json(f"/packages/{normalize_name(name)}/overall", params={"mirrors": "false"})["data"]
        return {r["date"]: int(r["downloads"]) for r in rows if r.get("category") == "without_mirrors"}
