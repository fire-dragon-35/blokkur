from __future__ import annotations

import threading
import time
from collections.abc import Callable

from blokkur.core.http_client import APIError, NotFoundError, RateLimitError
from blokkur.core.json_cache import JSONCache
from blokkur.core.parallel import run_each
from blokkur.core.progress import Progress
from blokkur.core.report import Report
from blokkur.packages.package_contract import DownloadHistory, PackageClients, PackageRef

GIVE_UP_AFTER = 3600.0
Say = Callable[[str], None]


class DownloadCounter:
    def __init__(self, clients: PackageClients, *, cache_hours: float = 24, workers: int = 8) -> None:
        self.clients = clients
        self.workers = max(1, workers)
        self.caches = {
            "npm": JSONCache("npm-download-history", ttl_hours=cache_hours),
            "pypi": JSONCache("pypi-download-history", ttl_hours=cache_hours),
        }

    def save(self) -> None:
        for cache in self.caches.values():
            cache.save()

    def count(self, refs: list[PackageRef], reports: dict[PackageRef, Report], say: Say) -> dict[PackageRef, DownloadHistory | None]:
        refs = list(dict.fromkeys(refs))
        npm = [r.name for r in refs if r.system == "npm"]
        pypi = [r.name for r in refs if r.system == "pypi"]
        self._prefetch_npm(npm)
        failed = {
            "npm": self._one_by_one("npm", npm, self._npm_one, self.workers, say),
            "pypi": self._one_by_one("pypi", pypi, self._pypi_one, min(4, self.workers), say),
        }
        counts: dict[PackageRef, DownloadHistory | None] = {}
        for ref in refs:
            counts[ref] = DownloadHistory.from_json(self.caches[ref.system].get(ref.name))
            if error := failed[ref.system].get(ref.name):
                reports[ref].errors["downloads"] = error
        return counts

    def _prefetch_npm(self, names: list[str]) -> None:
        cache = self.caches["npm"]
        unscoped = [n for n in dict.fromkeys(names) if not n.startswith("@") and not cache.has(n)]
        try:
            for name, daily in self.clients.npm.history_bulk(unscoped, DownloadHistory.DAYS).items():
                cache.set(name, self._stored(daily))
        except APIError:
            pass

    def _npm_one(self, name: str) -> list[int | None] | None:
        try:
            return self._stored(self.clients.npm.history(name, DownloadHistory.DAYS))
        except NotFoundError:
            return None

    def _pypi_one(self, name: str) -> list[int | None] | None:
        try:
            return self._stored(self.clients.stats.history(name))
        except NotFoundError:
            return None

    @staticmethod
    def _stored(daily: dict[str, int] | None) -> list[int | None] | None:
        history = DownloadHistory.from_daily(daily or {})
        return history.to_json() if history else None

    def _one_by_one(
        self, system: str, names: list[str], one: Callable[[str], list[int | None] | None], workers: int, say: Say
    ) -> dict[str, str]:
        cache = self.caches[system]
        todo = [n for n in dict.fromkeys(names) if not cache.has(n)]
        failed: dict[str, str] = {}
        if not todo:
            return failed
        lock = threading.Lock()
        meter = Progress(f"{system} downloads", len(todo), say)
        state = {"done": 0, "streak": 0, "paused_until": 0.0, "gave_up": False, "last_success": time.monotonic()}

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
            meter.tick()
            if done % 250 == 0:
                cache.save()

        try:
            run_each(job, todo, workers)
        finally:
            cache.save()
        meter.finish()
        if failed:
            say(f"{system} downloads: {len(failed)} of {len(todo)} failed (see errors on those rows)")
        return failed
