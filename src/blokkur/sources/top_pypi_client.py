from __future__ import annotations

from blokkur.core.http_client import JSONClient


class TopPyPIClient(JSONClient):
    BASE_URL = "https://hugovk.dev/top-pypi-packages"

    def top_projects(self, n: int) -> list[str]:
        rows = self._get_json("/top-pypi-packages.min.json")["rows"]
        return [row["project"] for row in rows[:n]]

    def last_month(self) -> dict[str, int]:
        rows = self._get_json("/top-pypi-packages.min.json")["rows"]
        return {row["project"].lower(): int(row["download_count"]) for row in rows}
