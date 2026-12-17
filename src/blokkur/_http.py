from __future__ import annotations

import random
import time
from typing import Any

import httpx

DEFAULT_USER_AGENT = "blokkur (+https://github.com/fire-dragon-35/blokkur)"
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
    def __init__(
        self,
        base_url: str,
        *,
        timeout: float = 30.0,
        max_retries: int = 4,
        backoff: float = 0.5,
        user_agent: str = DEFAULT_USER_AGENT,
        headers: dict[str, str] | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.max_retries = max_retries
        self.backoff = backoff
        self.max_wait = 60.0
        self._http = httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers={"User-Agent": user_agent, **(headers or {})},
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
        return _retry_after_seconds(response, self.max_wait)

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
                response = self._http.request(
                    method, path, params=params, headers=headers, json=json
                )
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
                        raise APIError(str(error)) from error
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
            time.sleep(self.backoff * 2**attempt + random.uniform(0, self.backoff))
        base = str(self._http.base_url).rstrip("/")
        raise ServerError(f"could not reach {base}{path}") from last_error

    def _get_json(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        return self._request("GET", path, params=params, headers=headers).json()

    def _post_json(
        self,
        path: str,
        body: Any,
        *,
        headers: dict[str, str] | None = None,
    ) -> Any:
        return self._request("POST", path, json=body, headers=headers).json()


def _retry_after_seconds(response: httpx.Response, cap: float = 60.0) -> float | None:
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    try:
        return min(float(value), cap)
    except ValueError:
        return None
