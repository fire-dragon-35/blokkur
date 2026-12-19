from __future__ import annotations

import os
import re
from pathlib import Path

PLACEHOLDER = re.compile(r"^<[^<>]*>$")


class EnvFile:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or Path.home() / ".config" / "blokkur" / ".env"

    def load(self) -> None:
        if not self.path.is_file():
            return
        for line in self.path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip().removeprefix("export ").strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if key and value and not PLACEHOLDER.match(value):
                os.environ.setdefault(key, value)
