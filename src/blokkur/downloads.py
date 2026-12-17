from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

from blokkur._http import APIError, NotFoundError, RateLimitError
from blokkur.cache import JSONCache
from blokkur.npm import NpmClient
from blokkur.pypistats import PyPIStatsClient

NPM_BULK = 128
GIVE_UP_AFTER = 3600.0


class DownloadCounter:
    def __init__(
        self,
        *,
        npm: NpmClient | None = None,
        stats: PyPIStatsClient | None = None,
        cache_hours: float = 24,
        workers: int = 8,
    ) -> None:
        if npm is None:
            npm = NpmClient(timeout=15, max_retries=2)
            npm.max_wait = 10
        if stats is None:
            stats = PyPIStatsClient(timeout=15, max_retries=1)
            stats.max_wait = 5
        self.npm, self.stats = npm, stats
        self.workers = max(1, workers)
        self.caches = {
            "npm": JSONCache("npm-downloads", ttl_hours=cache_hours),
            "pypi": JSONCache("pypi-downloads", ttl_hours=cache_hours),
        }

    def close(self) -> None:
        for cache in self.caches.values():
            cache.save()
        self.npm.close()
        self.stats.close()

    def __enter__(self) -> "DownloadCounter":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def fetch(self, refs, say: Callable[[str], None] = lambda m: None):
        refs = list(dict.fromkeys(refs))
        errors: dict = {}
        npm = [r.name for r in refs if r.system == "npm"]
        pypi = [r.name for r in refs if r.system == "pypi"]

        cache = self.caches["npm"]
        unscoped = [n for n in dict.fromkeys(npm) if not n.startswith("@") and not cache.has(n)]
        for start in range(0, len(unscoped), NPM_BULK):
            chunk = unscoped[start:start + NPM_BULK]
            try:
                for name, n in self.npm.downloads_bulk(chunk).items():
                    cache.set(name, n)
            except APIError:
                pass
        npm_failed = self._one_by_one("npm", npm, self._npm_one, self.workers, say)
        pypi_failed = self._one_by_one("pypi", pypi, self._pypi_one, min(4, self.workers), say)

        counts = {}
        for ref in refs:
            cache = self.caches[ref.system]
            counts[ref] = cache.get(ref.name) if cache.has(ref.name) else None
            failed = (npm_failed if ref.system == "npm" else pypi_failed).get(ref.name)
            if failed:
                errors[ref] = failed
        return counts, errors

    def _npm_one(self, name: str) -> int | None:
        try:
            return self.npm.downloads(name)
        except NotFoundError:
            return None

    def _pypi_one(self, name: str) -> int | None:
        try:
            return self.stats.recent(name).last_month
        except NotFoundError:
            return None

    def _one_by_one(self, system, names, one, workers, say) -> dict[str, str]:
        cache = self.caches[system]
        todo = [n for n in dict.fromkeys(names) if not cache.has(n)]
        failed: dict[str, str] = {}
        if not todo:
            return failed
        lock = threading.Lock()
        state = {"done": 0, "streak": 0, "paused_until": 0.0, "gave_up": False,
                 "last_success": time.monotonic()}

        def job(name: str) -> None:
            while True:
                while (left := state["paused_until"] - time.monotonic()) > 0:
                    time.sleep(min(left, 5.0))
                if state["gave_up"]:
                    failed[name] = "RateLimitError: refused for an hour, gave up"
                    break
                try:
                    cache.set(name, one(name))
                    with lock:
                        state["streak"] = 0
                        state["last_success"] = time.monotonic()
                    break
                except RateLimitError:
                    with lock:
                        if state["paused_until"] > time.monotonic():
                            continue
                        if time.monotonic() - state["last_success"] > GIVE_UP_AFTER:
                            state["gave_up"] = True
                            continue
                        state["streak"] += 1
                        wait = min(300.0, 5.0 * 2 ** (state["streak"] - 1))
                        state["paused_until"] = time.monotonic() + wait
                        say(f"{system} downloads: rate limited, pausing {wait:.0f}s")
                except APIError as error:
                    failed[name] = f"{type(error).__name__}: {error}"
                    break
            with lock:
                state["done"] += 1
                done = state["done"]
            if done % 250 == 0:
                cache.save()
                say(f"{system} downloads: {done}/{len(todo)}")

        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                list(pool.map(job, todo))
        finally:
            cache.save()
        if failed:
            say(f"{system} downloads: {len(failed)} of {len(todo)} failed (see errors on those rows)")
        return failed
