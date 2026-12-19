from __future__ import annotations

import json
import os
from typing import Any

import httpx

from blokkur.core.http_client import APIError, JSONClient


class AnthropicClient(JSONClient):
    BASE_URL = "https://api.anthropic.com/v1"
    TIMEOUT = 120.0
    MAX_WAIT = 120.0

    def __init__(self, api_key: str | None = None, *, transport: httpx.BaseTransport | None = None) -> None:
        api_key = api_key if api_key is not None else os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("set ANTHROPIC_API_KEY")
        super().__init__(headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"}, transport=transport)

    @staticmethod
    def label_params(*, model: str, system: list[dict], tool: dict, content: str) -> dict[str, Any]:
        return {
            "model": model,
            "max_tokens": 8000,
            "system": system,
            "tools": [tool],
            "tool_choice": {"type": "auto"},
            "output_config": {"effort": "low"},
            "messages": [{"role": "user", "content": content}],
        }

    @staticmethod
    def tool_input(message: dict[str, Any], tool: dict) -> dict[str, Any]:
        call = next((c for c in message.get("content", []) if c.get("type") == "tool_use"), None)
        if call is None:
            raise APIError(f"the model did not call {tool['name']} (stop: {message.get('stop_reason')})")
        return call.get("input", {})

    def tool_call(self, *, model: str, system: list[dict], tool: dict, content: str) -> dict[str, Any]:
        data = self._post_json("/messages", self.label_params(model=model, system=system, tool=tool, content=content))
        return self.tool_input(data, tool)

    def message(self, *, model: str, system: list[dict], tools: list[dict], messages: list[dict[str, Any]]) -> dict[str, Any]:
        return self._post_json(
            "/messages",
            {"model": model, "max_tokens": 4000, "system": system, "tools": tools, "output_config": {"effort": "low"}, "messages": messages},
        )

    def create_batch(self, requests: list[dict[str, Any]]) -> str:
        return self._post_json("/messages/batches", {"requests": requests})["id"]

    def batch(self, batch_id: str) -> dict[str, Any]:
        return self._get_json(f"/messages/batches/{batch_id}")

    def batch_results(self, batch_id: str) -> list[dict[str, Any]]:
        response = self._request("GET", f"/messages/batches/{batch_id}/results")
        return [json.loads(line) for line in response.text.splitlines() if line.strip()]

    def design_call(self, *, model: str, system: str, tool: dict, content: str, max_tokens: int, effort: str) -> tuple[dict[str, Any], dict[str, int]]:
        data = self._post_json(
            "/messages",
            {
                "model": model,
                "max_tokens": max_tokens,
                "system": system,
                "tools": [tool],
                "tool_choice": {"type": "auto"},
                "output_config": {"effort": effort},
                "messages": [{"role": "user", "content": content}],
            },
        )
        if data.get("stop_reason") == "max_tokens":
            raise APIError(f"the answer was cut off at {max_tokens} tokens")
        call = next((c for c in data.get("content", []) if c.get("type") == "tool_use"), None)
        if call is None:
            raise APIError(f"the model did not call {tool['name']} (stop: {data.get('stop_reason')})")
        usage = data.get("usage", {})
        return call.get("input", {}), {"input": usage.get("input_tokens", 0), "output": usage.get("output_tokens", 0)}
