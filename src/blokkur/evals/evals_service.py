from __future__ import annotations

import json
from pathlib import Path

from blokkur.core.progress import Progress, say_flushed
from blokkur.evals.evals_contract import GoldQuery, QueryResult, Validation

MODELS = ("claude-haiku-5-5", "claude-sonnet-5-5")
JUDGE = "claude-opus-5-5"
MIN_EXPECTED = 2
JUDGE_PRICE = (4.0 / 1e6, 20.0 / 1e6)


class EvalService:
    def __init__(self, agent, path: Path | None = None) -> None:
        self.agent = agent
        self.path = path or Path("evals/search.json")

    def run(self) -> list[QueryResult]:
        queries = [GoldQuery(item["question"], item["expected"]) for item in json.loads(self.path.read_text())]
        meter = Progress("eval questions", len(queries), say_flushed, every=30.0)
        results = []
        for query in queries:
            results.append(self._ask(query))
            meter.tick()
        return results

    def overall(self, results: list[QueryResult]) -> float:
        return sum(len(r.found) for r in results) / sum(len(r.query.expected) for r in results)

    def _ask(self, query: GoldQuery) -> QueryResult:
        picked, returned = self.agent.ask(query.question)
        return QueryResult(query, picked, [name for name in query.expected if name in returned])


class GoldValidator:
    TOOL = {
        "name": "answer",
        "description": "Record the question and the packages a good developer would pick.",
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "packages": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["question", "packages"],
        },
    }
    SYSTEM = (
        "You test a recommender of reusable packages (PyPI and npm). For a topic, write the plain question a developer would put to "
        "a coding agent (one sentence, natural words, no label names, e.g. \"how do I mock HTTP calls in tests?\"). Then answer it "
        "independently as a good developer: the up to 10 best known, widely used, maintained packages you would pick, "
        "each as registry:name with registry pypi or npm (e.g. pypi:pytest, npm:vitest). Record both with the answer tool."
    )

    def __init__(self, client) -> None:
        self.client = client
        self.cost = 0.0

    def validate(self, gold: list[dict], known: set[str], say=say_flushed) -> Validation:
        out = Validation()
        meter = Progress("validate gold set", len(gold), say, every=30.0)
        for item in gold:
            result, usage = self.client.design_call(
                model=JUDGE, system=self.SYSTEM, tool=self.TOOL, content=f"Topic: {item['label']}", max_tokens=6000, effort="low"
            )
            self.cost += usage["input"] * JUDGE_PRICE[0] + usage["output"] * JUDGE_PRICE[1]
            answer = {p.strip().lower() for p in result.get("packages", [])}
            agreed = [name for name in item["expected"] if name.lower() in answer and name in known]
            if len(agreed) < MIN_EXPECTED:
                out.dropped.append(f"{item['label']}: {len(item['expected'])} -> {len(agreed)}")
            else:
                out.changed += len(agreed) != len(item["expected"])
                out.kept.append({"question": result["question"], "expected": agreed})
            meter.tick()
        return out
