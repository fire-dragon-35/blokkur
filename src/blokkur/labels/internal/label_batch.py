from __future__ import annotations

import json
from typing import Any

from blokkur.labels.labels_contract import MAX_PRIMARY, MAX_SECONDARY, LabelItem, Labels, Taxonomy


def request_content(batch: list[LabelItem]) -> str:
    return json.dumps([item.payload(n) for n, item in enumerate(batch)])


def read_items(result: dict[str, Any], batch: list[LabelItem], taxonomy: Taxonomy) -> dict[str, Labels]:
    out: dict[str, Labels] = {}
    for entry in result.get("items", []):
        try:
            item = batch[int(entry.get("id"))]
        except (TypeError, ValueError, IndexError):
            continue
        if labels := to_labels(entry, taxonomy):
            out[item.key] = labels
    return out


def to_labels(entry: dict[str, Any], taxonomy: Taxonomy) -> Labels | None:
    given = [e for e in entry.get("labels") or [] if e.get("label") in taxonomy.labels]
    primary = list(dict.fromkeys(e["label"] for e in given if e.get("primary")))[:MAX_PRIMARY]
    if not primary:
        return None
    secondary = list(dict.fromkeys(e["label"] for e in given if not e.get("primary") and e["label"] not in primary))[:MAX_SECONDARY]
    return Labels(
        primary=primary,
        secondary=secondary,
        integrates_with=sorted({str(x).strip().lower() for x in entry.get("integrates_with") or [] if str(x).strip()}),
        kind=entry.get("kind") if entry.get("kind") in taxonomy.kinds else None,
    )
