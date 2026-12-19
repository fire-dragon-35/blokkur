from __future__ import annotations

import random
import time
from typing import Any

import httpx

USER_AGENT = "blokkur (+https://github.com/fire-dragon-35/blokkur)"
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})


class APIError(Exception):
    pass


class NotFoundError(APIError):
    pass


class RateLimitError(APIError):
    pass


class ServerError(APIError):
    pass


class JSONClient:
    BASE_URL = ""
    TIMEOUT = 30.0
    MAX_RETRIES = 4
    BACKOFF = 0.5
    MAX_WAIT = 60.0

    def __init__(
        self,
        *,
        base_url: str | None = None,
        headers: dict[str, str] | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.max_retries = self.MAX_RETRIES
        self.max_wait = self.MAX_WAIT
        self._http = httpx.Client(
            base_url=base_url or self.BASE_URL,
            timeout=self.TIMEOUT,
            headers={"User-Agent": USER_AGENT, **(headers or {})},
            follow_redirects=True,
            transport=transport,
        )

    def close(self) -> None:
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _is_rate_limited(self, response: httpx.Response) -> bool:
        return response.status_code == 429

    def _wait_seconds(self, response: httpx.Response) -> float | None:
        value = response.headers.get("Retry-After")
        try:
            return min(float(value), self.max_wait) if value is not None and float(value) > 0 else None
        except ValueError:
            return None

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        json: Any = None,
    ) -> httpx.Response:
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._http.request(method, path, params=params, headers=headers, json=json)
            except httpx.TransportError as error:
                last_error = error
            else:
                if response.status_code == 404:
                    raise NotFoundError(f"not found: {response.request.url}")
                limited = self._is_rate_limited(response)
                if not limited and response.status_code not in RETRY_STATUSES:
                    try:
                        response.raise_for_status()
                    except httpx.HTTPStatusError as error:
                        raise APIError(f"HTTP {response.status_code}: {response.request.url}: {response.text[:500]}") from error
                    return response
                last_error = None
                if attempt == self.max_retries:
                    if limited:
                        raise RateLimitError(f"rate limited: {response.request.url}")
                    raise ServerError(f"HTTP {response.status_code}: {response.request.url}")
                wait = self._wait_seconds(response)
                if wait is not None:
                    time.sleep(wait)
                    continue
            if attempt == self.max_retries:
                break
            time.sleep(self.BACKOFF * 2**attempt + random.uniform(0, self.BACKOFF))
        base = str(self._http.base_url).rstrip("/")
        raise ServerError(f"could not reach {base}{path}") from last_error

    def _get_json(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        return self._json("GET", path, params=params)

    def _post_json(self, path: str, body: Any) -> Any:
        return self._json("POST", path, json=body)

    def _json(self, method: str, path: str, **kwargs: Any) -> Any:
        attempt = 0
        while True:
            response = self._request(method, path, **kwargs)
            try:
                return response.json()
            except ValueError as error:
                if attempt == self.max_retries:
                    raise ServerError(f"invalid JSON from {response.request.url}") from error
            time.sleep(self.BACKOFF * 2**attempt + random.uniform(0, self.BACKOFF))
            attempt += 1
