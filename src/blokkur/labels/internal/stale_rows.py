from __future__ import annotations

from typing import Any

from blokkur.labels.labels_contract import LabelItem, Labels, Taxonomy

COLUMNS = "registry,name,description,labels_hash,integrates_with,kind"
SERVER_COLUMNS = COLUMNS + ",title"


def columns(table: str) -> str:
    return SERVER_COLUMNS if table == "mcp_servers" else COLUMNS


def stale_rows(rows: list[dict[str, Any]], taxonomy: Taxonomy) -> list[tuple[dict[str, Any], LabelItem]]:
    return [
        (row, item)
        for row in rows
        if (item := LabelItem.from_row(row)) and row.get("labels_hash") != item.fingerprint(taxonomy)
    ]


def to_update(row: dict[str, Any], item: LabelItem, labels: Labels, taxonomy: Taxonomy) -> dict[str, Any]:
    return {
        "registry": row["registry"],
        "name": row["name"],
        "labels": labels.all,
        "primary_labels": labels.primary,
        "integrates_with": labels.integrates_with,
        "kind": labels.kind,
        "labels_hash": item.fingerprint(taxonomy),
    }
