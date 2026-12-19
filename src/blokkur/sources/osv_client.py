from __future__ import annotations

from typing import Any

from blokkur.core.http_client import JSONClient

SEVERITIES = ("critical", "high", "moderate", "low")


class OSVClient(JSONClient):
    BASE_URL = "https://api.osv.dev/v1"
    TIMEOUT = 15.0
    MAX_RETRIES = 2

    def severity(self, advisory_id: str) -> str:
        return self.severity_of(self._get_json(f"/vulns/{advisory_id}"))

    @staticmethod
    def severity_of(record: dict[str, Any]) -> str:
        found = str((record.get("database_specific") or {}).get("severity") or "").lower()
        return found if found in SEVERITIES else "unknown"
