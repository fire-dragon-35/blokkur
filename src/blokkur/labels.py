from __future__ import annotations

import hashlib
import json
import os
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable

import httpx

from blokkur._http import DEFAULT_USER_AGENT, APIError, JSONClient

DEFAULT_MODEL = "claude-haiku-5-5"
BATCH = 20
MAX_TOOLS = 30


@dataclass(frozen=True)
class Taxonomy:
    version: int
    labels: dict[str, str]
    kinds: list[str]
    rules: dict[str, Any]

    @classmethod
    def load(cls, path: Path | None = None) -> "Taxonomy":
        data = tomllib.loads((path or Path(__file__).with_name("labels.toml")).read_text())
        labels = {
            f"{area}/{name}": text
            for area, block in data.items()
            if isinstance(block, dict) and "title" in block
            for name, text in block.items()
            if name != "title"
        }
        rules = data.get("rules", {})
        return cls(version=data["version"], labels=labels, kinds=list(rules.get("kind", [])), rules=rules)

    def prompt(self) -> str:
        lines = "\n".join(f"{name}: {text}" for name, text in self.labels.items())
        return (
            "You label software packages and MCP servers so developers and agents can find them.\n"
            f"For every item give {self.rules.get('labels_per_item', '1 to 5 labels')}, chosen only from the list below. "
            "Judge what the item does for someone building with it, not the words it uses.\n"
            "Label what it does, not how it is delivered: being an MCP server, CLI, plugin or SDK is its kind, never a label. "
            "Add a second or third label only for another main use, not for something it merely touches.\n"
            f"integrates_with: {self.rules.get('integrates_with', '')}.\n"
            f"kind: one of {', '.join(self.kinds)}.\n"
            "Record every item with the record_labels tool, using the item's id.\n\n"
            f"Labels:\n{lines}"
        )

    def tool(self) -> dict[str, Any]:
        return {
            "name": "record_labels",
            "description": "Record the labels of every item.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "labels": {
                                    "type": "array",
                                    "items": {"type": "string", "enum": list(self.labels)},
                                    "minItems": 1,
                                    "maxItems": 5,
                                },
                                "integrates_with": {"type": "array", "items": {"type": "string"}},
                                "kind": {"type": "string", "enum": self.kinds},
                            },
                            "required": ["id", "labels", "integrates_with", "kind"],
                        },
                    }
                },
                "required": ["items"],
            },
        }


@dataclass(frozen=True)
class Item:
    key: str
    name: str
    registry: str
    description: str
    tools: tuple[tuple[str, str], ...] = ()

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "Item":
        tools = tuple(
            (str(t.get("name") or ""), str(t.get("description") or "")[:160])
            for t in (row.get("tools") or [])[:MAX_TOOLS]
            if isinstance(t, dict)
        )
        registry = row.get("registry") or "mcp"
        return cls(
            key=f"{registry}:{row['name']}",
            name=row.get("title") or row["name"],
            registry=registry,
            description=(row.get("description") or "")[:600],
            tools=tools,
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
    labels: list[str]
    integrates_with: list[str]
    kind: str | None
    dropped: list[str] = field(default_factory=list)


class Labeller(JSONClient):
    def __init__(
        self,
        api_key: str | None = None,
        *,
        model: str | None = None,
        taxonomy: Taxonomy | None = None,
        workers: int = 4,
        timeout: float = 120.0,
        max_retries: int = 4,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        key = api_key if api_key is not None else os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("set ANTHROPIC_API_KEY")
        super().__init__(
            "https://api.anthropic.com/v1",
            timeout=timeout,
            max_retries=max_retries,
            user_agent=user_agent,
            headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
            transport=transport,
        )
        self.model = model or os.environ.get("BLOKKUR_LABEL_MODEL", DEFAULT_MODEL)
        self.taxonomy = taxonomy or Taxonomy.load()
        self.workers = max(1, workers)
        self.max_wait = 120.0
        self._system = [{"type": "text", "text": self.taxonomy.prompt(), "cache_control": {"type": "ephemeral"}}]
        self._tool = self.taxonomy.tool()

    def __enter__(self) -> "Labeller":
        return self

    def label(
        self, items: Iterable[Item], say: Callable[[str], None] = lambda m: None
    ) -> tuple[dict[str, Labels], dict[str, str]]:
        items = list({i.key: i for i in items}.values())
        batches = [items[s:s + BATCH] for s in range(0, len(items), BATCH)]
        found: dict[str, Labels] = {}
        failed: dict[str, str] = {}

        def run(batch: list[Item]) -> None:
            try:
                found.update(self._batch(batch))
            except APIError as error:
                for item in batch:
                    failed[item.key] = f"{type(error).__name__}: {error}"
            done = len(found) + len(failed)
            if done % 200 < BATCH:
                say(f"labelled {done}/{len(items)}")

        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            list(pool.map(run, batches))
        for item in items:
            if item.key not in found and item.key not in failed:
                failed[item.key] = "the model returned no labels for it"
        return found, failed

    def _batch(self, batch: list[Item]) -> dict[str, Labels]:
        body = {
            "model": self.model,
            "max_tokens": 4096,
            "system": self._system,
            "tools": [self._tool],
            "tool_choice": {"type": "tool", "name": "record_labels"},
            "messages": [
                {"role": "user", "content": json.dumps([i.payload(n) for n, i in enumerate(batch)])}
            ],
        }
        data = self._post_json("/messages", body)
        call = next((c for c in data.get("content", []) if c.get("type") == "tool_use"), None)
        if call is None:
            raise APIError("the model did not call record_labels")
        out: dict[str, Labels] = {}
        for entry in call.get("input", {}).get("items", []):
            try:
                item = batch[int(entry.get("id"))]
            except (TypeError, ValueError, IndexError):
                continue
            raw = [str(x) for x in entry.get("labels") or []]
            kept = list(dict.fromkeys(x for x in raw if x in self.taxonomy.labels))[:5]
            kind = entry.get("kind") if entry.get("kind") in self.taxonomy.kinds else None
            out[item.key] = Labels(
                labels=kept,
                integrates_with=sorted({str(x).strip().lower() for x in entry.get("integrates_with") or [] if str(x).strip()}),
                kind=kind,
                dropped=[x for x in raw if x not in self.taxonomy.labels],
            )
        return out


@dataclass
class EvalResult:
    items: int
    labelled: int
    primary_match: int
    precision: float
    recall: float
    dropped: int
    misses: list[tuple[str, list[str], list[str]]]

    def report(self) -> str:
        lines = [
            f"items: {self.items}, labelled: {self.labelled}",
            f"first label matches: {self.primary_match}/{self.labelled} ({self.primary_match / max(self.labelled, 1):.0%})",
            f"precision: {self.precision:.0%} of the model's labels are expected",
            f"recall: {self.recall:.0%} of the expected labels were found",
            f"labels outside the set, dropped: {self.dropped}",
            "biggest disagreements (item: expected -> got):",
        ]
        lines += [f"  {key}: {' '.join(want)} -> {' '.join(got) or '(none)'}" for key, want, got in self.misses[:20]]
        return "\n".join(lines)


def evaluate(labeller: Labeller, cases: list[dict[str, Any]], say: Callable[[str], None] = lambda m: None) -> EvalResult:
    items = [Item.from_row(c) for c in cases]
    expected = {Item.from_row(c).key: list(c["expected"]) for c in cases}
    got, _ = labeller.label(items, say)
    hits = given = wanted = primary = dropped = 0
    misses = []
    for key, want in expected.items():
        result = got.get(key)
        if result is None:
            continue
        overlap = set(want) & set(result.labels)
        hits += len(overlap)
        given += len(result.labels)
        wanted += len(want)
        dropped += len(result.dropped)
        if result.labels and result.labels[0] in want:
            primary += 1
        if len(overlap) < len(want):
            misses.append((key, want, result.labels, len(want) - len(overlap)))
    misses.sort(key=lambda m: -m[3])
    return EvalResult(
        items=len(cases),
        labelled=sum(1 for k in expected if k in got),
        primary_match=primary,
        precision=hits / max(given, 1),
        recall=hits / max(wanted, 1),
        dropped=dropped,
        misses=[(k, w, g) for k, w, g, _ in misses],
    )
