from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from collections.abc import Callable

from blokkur.core.http_client import APIError, NotFoundError


@dataclass
class Report:
    errors: dict[str, str] = field(default_factory=dict)
    unavailable: dict[str, str] = field(default_factory=dict)

    def attempt(self, source: str, fn: Callable[[], Any]) -> Any:
        try:
            return fn()
        except APIError as error:
            self.fail(source, error)
            return None

    def fail(self, source: str, error: Exception) -> None:
        if isinstance(error, NotFoundError):
            self.unavailable[source] = f"no data: {error}"
        else:
            self.errors[source] = f"{type(error).__name__}: {error}"

    def merge(self, other: Report) -> None:
        self.errors.update(other.errors)
        self.unavailable.update(other.unavailable)
