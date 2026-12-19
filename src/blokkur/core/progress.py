from __future__ import annotations

import sys
import threading
import time
from collections.abc import Callable

Say = Callable[[str], None]


def say_flushed(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _span(seconds: float) -> str:
    minutes = int(seconds // 60)
    return f"{minutes // 60}h{minutes % 60:02d}m" if minutes >= 60 else f"{minutes}m"


class Progress:
    def __init__(self, label: str, total: int, say: Say = say_flushed, every: float = 60.0) -> None:
        self.label = label
        self.total = total
        self.say = say
        self.every = every
        self.done = 0
        self.started = time.monotonic()
        self.last = self.started
        self.lock = threading.Lock()
        say(f"{label} 0/{total:,}")

    def tick(self, n: int = 1) -> None:
        with self.lock:
            self.done += n
            now = time.monotonic()
            if now - self.last < self.every:
                return
            self.last = now
        self.report()

    def report(self) -> None:
        elapsed = time.monotonic() - self.started
        rate = self.done / elapsed if elapsed > 0 else 0.0
        eta = f" · eta {_span((self.total - self.done) / rate)}" if rate > 0 and self.done < self.total else ""
        self.say(f"{self.label} {self.done:,}/{self.total:,} · {_span(elapsed)} · {rate:.1f}/s{eta}")

    def finish(self) -> None:
        self.report()
