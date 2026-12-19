from __future__ import annotations

from dataclasses import dataclass

TIERS = ("pro", "site")
PREFIX = "blk_"


@dataclass(frozen=True)
class NewKey:
    id: str
    key: str
    tier: str
    owner: str
