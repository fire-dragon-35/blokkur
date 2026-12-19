from __future__ import annotations

import sys
import time
import traceback
from datetime import date
from pathlib import Path

from blokkur.core.progress import say_flushed
from blokkur.nightly.internal.lock_file import LockFile
from blokkur.nightly.internal.tee import Tee
from blokkur.nightly.nightly_contract import LOCK_NAME, NightlyReport, Phase


class NightlyService:
    def __init__(self, phases: list[Phase], log_dir: Path = Path("log")) -> None:
        self.phases = phases
        self.log_dir = log_dir
        self.lock = LockFile(log_dir / LOCK_NAME)

    def run(self) -> NightlyReport | None:
        if not self.lock.acquire():
            say_flushed(f"nightly: another run holds {self.lock.path}, exiting")
            return None
        stderr = sys.stderr
        with open(self.log_dir / f"nightly-{date.today().isoformat()}.log", "a") as log:
            sys.stderr = Tee(stderr, log)
            try:
                return self._phases()
            finally:
                sys.stderr = stderr
                self.lock.release()

    def _phases(self) -> NightlyReport:
        report = NightlyReport()
        started = time.monotonic()
        for phase in self.phases:
            say_flushed(f"phase: {phase.name}")
            begun = time.monotonic()
            try:
                for key, value in phase.run().items():
                    report.totals[key] = report.totals.get(key, 0) + value
            except Exception as error:
                report.failed.append(phase.name)
                say_flushed(f"phase {phase.name} failed: {type(error).__name__}: {error}")
                say_flushed(traceback.format_exc())
            say_flushed(f"phase {phase.name} took {(time.monotonic() - begun) / 60:.1f}m")
        report.seconds = time.monotonic() - started
        say_flushed(report.line())
        return report
