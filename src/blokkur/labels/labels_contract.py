from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MAX_TOOLS = 30
MAX_PRIMARY = 3
MAX_SECONDARY = 3
MIN_PRIMARY_PACKAGES = 10
TREE_PATH = Path(__file__).parent / "tree.json"

KINDS = ["library", "framework", "sdk", "cli", "mcp-server", "plugin", "app", "language"]
INTEGRATES_WITH = "lowercase names of the products, services and technologies it works with, e.g. slack, postgres, stripe, openai"


@dataclass(frozen=True)
class Taxonomy:
    version: str
    labels: dict[str, str]
    kinds: list[str] = field(default_factory=lambda: list(KINDS))

    @classmethod
    def from_labels(cls, labels: dict[str, str]) -> Taxonomy:
        return cls(version=hashlib.sha256(json.dumps(labels, sort_keys=True).encode()).hexdigest()[:8], labels=labels)

    @classmethod
    def load(cls, path: Path = TREE_PATH) -> Taxonomy:
        data = json.loads(path.read_text())
        return cls.from_labels({s["name"]: s["definition"] for area in data["areas"] for s in area["sublabels"]})

    @property
    def areas(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for name in self.labels:
            out.setdefault(name.split("/", 1)[0], []).append(name)
        return out

    def without(self, names: set[str]) -> Taxonomy:
        return Taxonomy.from_labels({n: d for n, d in self.labels.items() if n not in names})

    def save(self, path: Path = TREE_PATH) -> None:
        areas = [{"name": area, "sublabels": [{"name": n, "definition": self.labels[n]} for n in names]} for area, names in self.areas.items()]
        path.write_text(json.dumps({"areas": areas}, indent=2, ensure_ascii=False) + "\n")

    def listing(self) -> str:
        return "\n".join(f"{name}: {text}" for name, text in self.labels.items())

    def prompt(self) -> str:
        return (
            "You label software packages and MCP servers so developers and agents can find them when they ask "
            "\"I'm building X, what should I use?\".\n"
            f"For every item give 1 to {MAX_PRIMARY} primary labels (primary true: what it is mainly for) and 0 to {MAX_SECONDARY} secondary labels "
            "(primary false: other real uses), chosen only from the list below, most specific first. Never repeat a label. "
            "Judge what the item does for someone building with it, not the words it uses.\n"
            "Label what it does, not how it is delivered: being an MCP server, CLI, plugin or SDK is its kind, never a label.\n"
            f"integrates_with: {INTEGRATES_WITH}.\n"
            f"kind: one of {', '.join(self.kinds)}.\n"
            "Record every item with the record_labels tool, using the item's id.\n\n"
            f"Labels:\n{self.listing()}"
        )

    def tool(self) -> dict[str, Any]:
        names = list(self.labels)
        item = {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "labels": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"label": {"type": "string", "enum": names}, "primary": {"type": "boolean"}},
                        "required": ["label", "primary"],
                        "additionalProperties": False,
                    },
                },
                "integrates_with": {"type": "array", "items": {"type": "string"}},
                "kind": {"type": "string", "enum": self.kinds},
            },
            "required": ["id", "labels", "integrates_with", "kind"],
            "additionalProperties": False,
        }
        return {
            "name": "record_labels",
            "description": "Record the labels of every item.",
            "strict": True,
            "input_schema": {
                "type": "object",
                "properties": {"items": {"type": "array", "items": item}},
                "required": ["items"],
                "additionalProperties": False,
            },
        }


@dataclass(frozen=True)
class LabelItem:
    key: str
    name: str
    registry: str
    description: str
    tools: tuple[tuple[str, str], ...] = ()

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> LabelItem:
        registry = row.get("registry") or "mcp"
        return cls(
            key=f"{registry}:{row['name']}",
            name=row.get("title") or row["name"],
            registry=registry,
            description=(row.get("description") or "")[:600],
            tools=tuple(
                (str(t.get("name") or ""), str(t.get("description") or "")[:160])
                for t in (row.get("tools") or [])[:MAX_TOOLS]
                if isinstance(t, dict)
            ),
        )

    def payload(self, index: int) -> dict[str, Any]:
        out: dict[str, Any] = {"id": str(index), "name": self.name, "registry": self.registry}
        if self.description:
            out["description"] = self.description
        if self.tools:
            out["tools"] = [{"name": n, "description": d} for n, d in self.tools]
        return out

    def fingerprint(self, taxonomy: Taxonomy) -> str:
        text = json.dumps([taxonomy.version, self.name, self.description, self.tools])
        return hashlib.sha256(text.encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Labels:
    primary: list[str]
    secondary: list[str]
    integrates_with: list[str]
    kind: str | None

    @property
    def all(self) -> list[str]:
        return self.primary + self.secondary


@dataclass
class LabelRun:
    table: str
    total: int
    todo: int
    updates: list[dict[str, Any]]
    failed: dict[str, str]
