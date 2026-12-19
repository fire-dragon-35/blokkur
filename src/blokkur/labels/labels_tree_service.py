from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any
from collections.abc import Callable

from blokkur.core.http_client import APIError
from blokkur.core.parallel import run_each
from blokkur.core.progress import Progress
from blokkur.labels.internal.tree_prompts import CHUNK_SYSTEM, MERGE_SYSTEM, chunk_tool, merge_tool
from blokkur.sources.anthropic_client import AnthropicClient
from blokkur.store.store_repository import StoreRepository

MODEL = "claude-opus-5-5"
INPUT_PRICE = 4.0 / 1e6
OUTPUT_PRICE = 20.0 / 1e6
CHUNK = 1250
DESCRIPTION = 160
CHARS_PER_TOKEN = 3.0
CHUNK_OUTPUT_GUESS = 9000
MERGE_OUTPUT_GUESS = 40000
TREE_PATH = Path(__file__).parent / "tree.json"
Say = Callable[[str], None]


class DesignClient(AnthropicClient):
    TIMEOUT = 900.0
    MAX_WAIT = 120.0


class TreeService:
    def __init__(self, *, client: AnthropicClient | None = None, workers: int = 4, path: Path = TREE_PATH) -> None:
        self.client = client or DesignClient()
        self.workers = workers
        self.path = path
        self.tokens = {"input": 0, "output": 0}

    def close(self) -> None:
        self.client.close()

    def __enter__(self) -> TreeService:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @property
    def cost(self) -> float:
        return self.tokens["input"] * INPUT_PRICE + self.tokens["output"] * OUTPUT_PRICE

    def lines(self, store: StoreRepository) -> list[str]:
        rows = store.rows("packages", "registry,name,description") + [
            {**row, "registry": "mcp"} for row in store.rows("mcp_servers", "name,description")
        ]
        lines = [f"{r['registry']}|{r['name']}|{(r.get('description') or '')[:DESCRIPTION].replace(chr(10), ' ')}" for r in rows]
        random.Random(1).shuffle(lines)
        return lines

    def chunks(self, lines: list[str]) -> list[list[str]]:
        return [lines[i:i + CHUNK] for i in range(0, len(lines), CHUNK)]

    def estimate(self, chunks: list[list[str]]) -> float:
        chars = sum(len(line) + 1 for chunk in chunks for line in chunk)
        chunk_in = chars / CHARS_PER_TOKEN + len(chunks) * len(CHUNK_SYSTEM) / CHARS_PER_TOKEN
        merge_in = len(chunks) * CHUNK_OUTPUT_GUESS * 0.6
        return (chunk_in + merge_in) * INPUT_PRICE + (len(chunks) * CHUNK_OUTPUT_GUESS + MERGE_OUTPUT_GUESS) * OUTPUT_PRICE

    def _call(self, system: str, tool: dict, content: str, max_tokens: int, effort: str) -> dict[str, Any]:
        result, usage = self.client.design_call(model=MODEL, system=system, tool=tool, content=content, max_tokens=max_tokens, effort=effort)
        self.tokens["input"] += usage["input"]
        self.tokens["output"] += usage["output"]
        return result

    def propose(self, chunk: list[str]) -> list[dict[str, str]]:
        result = self._call(CHUNK_SYSTEM, chunk_tool(), "\n".join(chunk), 16000, "low")
        return [s for s in result.get("sublabels", []) if s.get("name") and s.get("definition")]

    def design(self, chunks: list[list[str]], say: Say = lambda m: None) -> dict[str, Any]:
        proposals = self._load_proposals()
        if not proposals:
            meter = Progress("design tree: chunks", len(chunks), say)

            def run(chunk: list[str]) -> None:
                proposals.append(self.propose(chunk))
                meter.tick()
                say(f"chunk {len(proposals)}/{len(chunks)} done, ${self.cost:.2f} so far")

            run_each(run, chunks, self.workers)
            self.proposals_path.write_text(json.dumps(proposals, ensure_ascii=False))
        flat = "\n".join(f"{s['name']}: {s['definition']}" for group in proposals for s in group)
        say(f"merging {sum(map(len, proposals))} proposed sublabels, ${self.cost:.2f} so far")
        tree = self._call(MERGE_SYSTEM, merge_tool(), flat, 64000, "medium")
        if not tree.get("areas"):
            raise APIError(f"the merge returned no areas: {str(tree)[:200]}")
        self.path.write_text(json.dumps(tree, indent=2, ensure_ascii=False) + "\n")
        return tree

    @property
    def proposals_path(self) -> Path:
        return self.path.with_name("tree-proposals.json")

    def _load_proposals(self) -> list[list[dict[str, str]]]:
        return json.loads(self.proposals_path.read_text()) if self.proposals_path.is_file() else []
