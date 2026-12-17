from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from blokkur._http import APIError
from blokkur.pypi import normalize_name

DOWNLOADS_TABLE = "bigquery-public-data.pypi.file_downloads"


class QueryTooExpensiveError(APIError):
    pass


@dataclass(frozen=True)
class DailyCount:
    date: date
    downloads: int


@dataclass(frozen=True)
class ProjectCount:
    project: str
    downloads: int


class BigQueryRunner:
    def __init__(
        self,
        project: str | None = None,
        *,
        max_gb: float = 50.0,
        client: Any = None,
    ) -> None:
        if client is None:
            try:
                from google.cloud import bigquery
            except ImportError as error:
                raise ImportError(
                    'BigQuery support needs: pip install "blokkur[bigquery]"'
                ) from error
            client = bigquery.Client(project=project)
        self._client = client
        self.max_gb = max_gb

    def _run(self, sql: str, params: list[tuple[str, str, Any]]) -> list[Any]:
        from google.cloud import bigquery

        query_params = [bigquery.ScalarQueryParameter(n, t, v) for n, t, v in params]
        max_bytes = int(self.max_gb * 1e9)

        dry = self._client.query(
            sql,
            job_config=bigquery.QueryJobConfig(
                query_parameters=query_params, dry_run=True, use_query_cache=False
            ),
        )
        if dry.total_bytes_processed > max_bytes:
            raise QueryTooExpensiveError(
                f"query would scan {dry.total_bytes_processed / 1e9:.1f} GB, "
                f"over the {self.max_gb} GB limit; narrow the date range or raise max_gb"
            )
        job = self._client.query(
            sql,
            job_config=bigquery.QueryJobConfig(
                query_parameters=query_params, maximum_bytes_billed=max_bytes
            ),
        )
        return list(job.result())

    def estimate_gb(self, sql: str) -> float:
        from google.cloud import bigquery

        dry = self._client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True))
        return dry.total_bytes_processed / 1e9


class PyPIBigQuery(BigQueryRunner):
    def __init__(
        self,
        project: str | None = None,
        *,
        max_gb: float = 50.0,
        pip_only: bool = False,
        client: Any = None,
    ) -> None:
        super().__init__(project, max_gb=max_gb, client=client)
        self.pip_only = pip_only

    def _installer_filter(self) -> str:
        return "AND details.installer.name = 'pip'" if self.pip_only else ""


    def downloads(self, name: str, *, days: int = 30) -> int:
        sql = f"""
            SELECT COUNT(*) AS downloads
            FROM `{DOWNLOADS_TABLE}`
            WHERE file.project = @project
              AND DATE(timestamp) BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL @days DAY)
                                      AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
              {self._installer_filter()}
        """
        rows = self._run(sql, [("project", "STRING", normalize_name(name)), ("days", "INT64", days)])
        return int(rows[0]["downloads"]) if rows else 0

    def daily(self, name: str, *, days: int = 180) -> list[DailyCount]:
        sql = f"""
            SELECT DATE(timestamp) AS day, COUNT(*) AS downloads
            FROM `{DOWNLOADS_TABLE}`
            WHERE file.project = @project
              AND DATE(timestamp) BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL @days DAY)
                                      AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
              {self._installer_filter()}
            GROUP BY day
            ORDER BY day
        """
        rows = self._run(sql, [("project", "STRING", normalize_name(name)), ("days", "INT64", days)])
        return [DailyCount(date=r["day"], downloads=int(r["downloads"])) for r in rows]

    def top_projects(self, *, days: int = 30, limit: int = 1000) -> list[ProjectCount]:
        sql = f"""
            SELECT file.project AS project, COUNT(*) AS downloads
            FROM `{DOWNLOADS_TABLE}`
            WHERE DATE(timestamp) BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL @days DAY)
                                      AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
              {self._installer_filter()}
            GROUP BY project
            ORDER BY downloads DESC
            LIMIT @limit
        """
        rows = self._run(sql, [("days", "INT64", days), ("limit", "INT64", limit)])
        return [ProjectCount(project=r["project"], downloads=int(r["downloads"])) for r in rows]
