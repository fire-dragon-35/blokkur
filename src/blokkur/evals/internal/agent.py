from __future__ import annotations

import json
from typing import Any

from blokkur.search.search_contract import SearchInput
from blokkur.search.search_service import SearchService
from blokkur.sources.anthropic_client import AnthropicClient

MAX_TURNS = 6
MAX_LABELS = 5
DESCRIPTION = 100


class SearchAgent:
    def __init__(self, client: AnthropicClient, model: str, service: SearchService, overview: dict[str, Any]) -> None:
        self.client = client
        self.model = model
        self.service = service
        self.tools = [
            {
                "name": "search",
                "description": "For each label, its top rows by rank_score, primary members first.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "labels": {"type": "array", "items": {"type": "string", "enum": list(service.taxonomy.labels)}},
                        "limit": {"type": "integer", "description": "rows per label, at most 50"},
                    },
                    "required": ["labels"],
                },
            }
        ]
        self.system = [
            {
                "type": "text",
                "text": (
                    "You are an agent that uses blokkur to find packages. A developer asks what to use. blokkur has no free-text search: "
                    "you pick labels from the labels() output below and call the search tool with them; it returns the top rows per label. "
                    "Pick the one or two labels that fit each part of the need, search (more than once if the need has several parts), "
                    "then answer with the packages you would recommend.\n\nlabels() output:\n" + json.dumps(overview, separators=(",", ":"))
                ),
                "cache_control": {"type": "ephemeral"},
            }
        ]

    def ask(self, question: str) -> tuple[list[str], list[str]]:
        messages: list[dict[str, Any]] = [{"role": "user", "content": question}]
        called: list[str] = []
        returned: dict[str, None] = {}
        for _ in range(MAX_TURNS):
            reply = self.client.message(model=self.model, system=self.system, tools=self.tools, messages=messages)
            calls = [block for block in reply.get("content", []) if block.get("type") == "tool_use"]
            if not calls:
                break
            messages += [{"role": "assistant", "content": reply["content"]}]
            results = []
            for call in calls:
                labels = [x for x in call["input"].get("labels", []) if x in self.service.taxonomy.labels][:MAX_LABELS]
                limit = call["input"].get("limit") or 10
                found = self.service.search(SearchInput(labels, limit if isinstance(limit, int) else 10)) if labels else {}
                called += labels
                for rows in found.values():
                    returned.update(dict.fromkeys(f"{row['registry']}:{row['name']}" for row in rows))
                shown = {label: [{"name": f"{r['registry']}:{r['name']}", "rank_score": r.get("rank_score"), "description": (r.get("description") or "")[:DESCRIPTION]} for r in rows] for label, rows in found.items()}
                results.append({"type": "tool_result", "tool_use_id": call["id"], "content": json.dumps(shown, separators=(",", ":"))})
            messages.append({"role": "user", "content": results})
        return called, list(returned)
