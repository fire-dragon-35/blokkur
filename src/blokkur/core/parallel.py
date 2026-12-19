from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar
from collections.abc import Callable, Iterable

from blokkur.core.progress import Progress

T = TypeVar("T")
R = TypeVar("R")


def run_each(fn: Callable[[T], R], items: Iterable[T], workers: int, progress: Progress | None = None) -> list[R]:
    items = list(items)

    def call(item: T) -> R:
        result = fn(item)
        if progress:
            progress.tick()
        return result

    if len(items) <= 1 or workers <= 1:
        return [call(item) for item in items]
    with ThreadPoolExecutor(max_workers=min(workers, len(items))) as pool:
        return list(pool.map(call, items))
