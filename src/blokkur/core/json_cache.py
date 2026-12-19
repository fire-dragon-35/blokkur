from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

_MISSING = object()


def cache_dir() -> Path:
    base = os.environ.get("BLOKKUR_CACHE_DIR")
    if base:
        return Path(base)
    xdg = os.environ.get("XDG_CACHE_HOME")
    return Path(xdg) / "blokkur" if xdg else Path.home() / ".cache" / "blokkur"


class JSONCache:
    def __init__(self, name: str, *, ttl_hours: float = 24, directory: Path | None = None) -> None:
        self.ttl = ttl_hours * 3600
        self.path = (directory or cache_dir()) / f"{name}.json"
        self._lock = threading.Lock()
        self._dirty = False
        self._data: dict[str, list[Any]] = {}
        if self.ttl > 0 and self.path.exists():
            try:
                self._data = json.loads(self.path.read_text())
            except (OSError, ValueError):
                self._data = {}

    def get(self, key: str, default: Any = None) -> Any:
        value = self._lookup(key)
        return default if value is _MISSING else value

    def has(self, key: str) -> bool:
        return self._lookup(key) is not _MISSING

    def _lookup(self, key: str) -> Any:
        with self._lock:
            entry = self._data.get(key)
        if not entry or (self.ttl > 0 and time.time() - entry[0] > self.ttl):
            return _MISSING
        return entry[1]

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._data[key] = [time.time(), value]
            self._dirty = True

    def save(self) -> None:
        if self.ttl <= 0 or not self._dirty:
            return
        now = time.time()
        with self._lock:
            fresh = {k: v for k, v in self._data.items() if now - v[0] <= self.ttl}
            self._dirty = False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(fresh))
        tmp.replace(self.path)
