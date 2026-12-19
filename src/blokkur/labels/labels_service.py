from __future__ import annotations

import os
import time
from collections import Counter
from typing import Any
from collections.abc import Callable

from blokkur.core.http_client import APIError
from blokkur.core.progress import Progress
from blokkur.labels.internal.label_batch import read_items, request_content
from blokkur.labels.internal.stale_rows import columns, stale_rows, to_update
from blokkur.labels.labels_contract import MIN_PRIMARY_PACKAGES, LabelItem, LabelRun, Labels, Taxonomy
from blokkur.sources.anthropic_client import AnthropicClient
from blokkur.store.store_repository import StoreRepository

DEFAULT_MODEL = "claude-haiku-5-5"
BATCH = 25
REQUESTS_PER_BATCH = 200
POLL_SECONDS = 30
MAX_PRUNE_ROUNDS = 3
CHARS_PER_TOKEN = 4
OUTPUT_TOKENS_PER_ITEM = 100
INPUT_PRICE = 0.05 / 1e6
OUTPUT_PRICE = 0.25 / 1e6
Say = Callable[[str], None]


class LabelService:
    def __init__(self, *, client: AnthropicClient | None = None, model: str | None = None, taxonomy: Taxonomy | None = None) -> None:
        self.client = client or AnthropicClient()
        self.model = model or os.environ.get("BLOKKUR_LABEL_MODEL", DEFAULT_MODEL)
        self.taxonomy = taxonomy or Taxonomy.load()
        self.tokens = {"input": 0, "output": 0, "cache_read": 0}

    def close(self) -> None:
        self.client.close()

    def __enter__(self) -> LabelService:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @property
    def cost(self) -> float:
        return self.tokens["input"] * INPUT_PRICE + self.tokens["output"] * OUTPUT_PRICE

    def estimate(self, items: list[LabelItem]) -> float:
        prompt = len(self.taxonomy.prompt()) // CHARS_PER_TOKEN
        groups = [items[s:s + BATCH] for s in range(0, len(items), BATCH)]
        tokens = sum(len(request_content(g)) // CHARS_PER_TOKEN + prompt for g in groups)
        return tokens * INPUT_PRICE + len(items) * OUTPUT_TOKENS_PER_ITEM * OUTPUT_PRICE

    def _system(self) -> list[dict]:
        return [{"type": "text", "text": self.taxonomy.prompt(), "cache_control": {"type": "ephemeral"}}]

    def _params(self, batch: list[LabelItem]) -> dict[str, Any]:
        return self.client.label_params(model=self.model, system=self._system(), tool=self.taxonomy.tool(), content=request_content(batch))

    def _count(self, message: dict[str, Any]) -> None:
        usage = message.get("usage", {})
        self.tokens["input"] += usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0)
        self.tokens["cache_read"] += usage.get("cache_read_input_tokens", 0)
        self.tokens["output"] += usage.get("output_tokens", 0)

    def label_sync(self, items: list[LabelItem], say: Say = lambda m: None) -> tuple[dict[str, Labels], dict[str, str]]:
        found: dict[str, Labels] = {}
        failed: dict[str, str] = {}
        meter = Progress("label (sync)", len(items), say)
        for start in range(0, len(items), BATCH):
            batch = items[start:start + BATCH]
            try:
                message = self.client._post_json("/messages", self._params(batch))
                self._count(message)
                found.update(read_items(self.client.tool_input(message, self.taxonomy.tool()), batch, self.taxonomy))
            except APIError as error:
                failed.update({item.key: f"{type(error).__name__}: {error}" for item in batch})
            meter.tick(len(batch))
        return found, self._missing(items, found, failed)

    def label_batched(self, items: list[LabelItem], say: Say = lambda m: None) -> tuple[dict[str, Labels], dict[str, str]]:
        groups = [items[s:s + BATCH] for s in range(0, len(items), BATCH)]
        ids: list[str] = []
        for start in range(0, len(groups), REQUESTS_PER_BATCH):
            requests = [{"custom_id": str(n), "params": self._params(groups[n])} for n in range(start, min(start + REQUESTS_PER_BATCH, len(groups)))]
            ids.append(self.client.create_batch(requests))
            say(f"batch {ids[-1]}: {len(requests)} requests")
        meter = Progress("label (batch requests)", len(groups), say)
        done = 0
        while True:
            statuses = [self.client.batch(i) for i in ids]
            finished = sum(sum(v for k, v in s["request_counts"].items() if k != "processing") for s in statuses)
            meter.tick(finished - done)
            done = finished
            if all(s["processing_status"] == "ended" for s in statuses):
                break
            time.sleep(POLL_SECONDS)
        meter.finish()
        found: dict[str, Labels] = {}
        failed: dict[str, str] = {}
        for batch_id in ids:
            for entry in self.client.batch_results(batch_id):
                group = groups[int(entry["custom_id"])]
                result = entry["result"]
                if result["type"] != "succeeded":
                    failed.update({i.key: f"batch {result['type']}" for i in group})
                    continue
                self._count(result["message"])
                try:
                    found.update(read_items(self.client.tool_input(result["message"], self.taxonomy.tool()), group, self.taxonomy))
                except APIError as error:
                    failed.update({i.key: str(error) for i in group})
        return found, self._missing(items, found, failed)

    @staticmethod
    def _missing(items: list[LabelItem], found: dict[str, Labels], failed: dict[str, str]) -> dict[str, str]:
        return {**{i.key: "the model returned no labels for it" for i in items if i.key not in found}, **failed}

    def prune(self, found: dict[str, Labels], items: dict[str, LabelItem], say: Say = lambda m: None) -> dict[str, Labels]:
        for round_number in range(1, MAX_PRUNE_ROUNDS + 1):
            counts = Counter(label for labels in found.values() for label in labels.primary)
            rare = {name for name in self.taxonomy.labels if counts[name] < MIN_PRIMARY_PACKAGES}
            if not rare:
                break
            say(f"prune round {round_number}: {len(rare)} of {len(self.taxonomy.labels)} sublabels carried as primary by fewer than {MIN_PRIMARY_PACKAGES} packages")
            self.taxonomy = self.taxonomy.without(rare)
            redo: list[LabelItem] = []
            for key, labels in list(found.items()):
                primary = [x for x in labels.primary if x not in rare]
                if primary:
                    found[key] = Labels(primary, [x for x in labels.secondary if x not in rare], labels.integrates_with, labels.kind)
                else:
                    del found[key]
                    redo.append(items[key])
            say(f"relabelling {len(redo)} items with the pruned tree")
            again, _ = self.label_batched(redo, say) if len(redo) > 2000 else self.label_sync(redo, say)
            found.update(again)
        return found

    def relabel(self, store: StoreRepository, tables: list[str], *, limit: int | None = None, sync: bool = False, budget: float | None = None, say: Say = lambda m: None) -> dict[str, LabelRun]:
        rows = {table: store.rows(table, columns(table)) for table in tables}
        stale = {table: stale_rows(rows[table], self.taxonomy) for table in tables}
        items = [item for table in tables for _, item in stale[table]][:limit]
        say(f"{len(items)} of {sum(map(len, rows.values()))} rows need labels")
        if budget is not None and (cost := self.estimate(items)) > budget:
            say(f"estimated label cost ${cost:.2f} is over the budget ${budget:.2f}, skipping labels")
            items = []
        found, failed = self.label_sync(items, say) if sync else self.label_batched(items, say)
        if not sync and items and len(items) == sum(map(len, rows.values())):
            found = self.prune(found, {item.key: item for item in items}, say)
        return {
            table: LabelRun(
                table=table,
                total=len(rows[table]),
                todo=len(stale[table]),
                updates=[to_update(row, item, found[item.key], self.taxonomy) for row, item in stale[table] if item.key in found],
                failed={k: v for k, v in failed.items() if k in {item.key for _, item in stale[table]}},
            )
            for table in tables
        }
