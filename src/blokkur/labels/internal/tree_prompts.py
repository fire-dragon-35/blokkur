from __future__ import annotations

from typing import Any

CHUNK_SYSTEM = (
    "You design a label vocabulary so that coding agents can answer \"I'm building X, what should I use?\".\\n"
    "You get software packages, one per line as registry|name|description. Propose sublabels named after the need "
    "a developer has, not after the package's technology or origin: testing/mocking, security/password-hashing, "
    "scheduling/cron. Format: area/sublabel, lowercase, hyphens, area is a broad field (testing, data, web, security), "
    "sublabel is a specific need inside it. Give each a one-sentence definition that says what need it covers and "
    "what it excludes when that matters. Reuse one sublabel for many packages; propose only sublabels that at least "
    "5 packages in this list would carry. Aim for 100 to 200 sublabels. Do not use GitHub topics, kinds (library, cli, sdk) "
    "or delivery forms (mcp-server, plugin) as labels. Record them with the record_sublabels tool."
).replace("\\n", "\n")

MERGE_SYSTEM = (
    "You merge proposed sublabels from several chunks of a package catalog into one final label tree for coding agents "
    "asking \"what should I use for X?\". Dedupe synonyms and near-duplicates, make names consistent (area/sublabel, lowercase, "
    "hyphens, singular areas where natural), split sublabels that are too broad, and drop ones too narrow to matter. "
    "Result: 25 to 40 areas, each with the sublabels that belong to it, every sublabel named after a need, with one short "
    "definition (one sentence) that separates it from its neighbours. Every sublabel name starts with its area and a slash. "
    "Aim for 400 to 700 sublabels in total. Record the tree with the record_tree tool."
)


def chunk_tool() -> dict[str, Any]:
    return {
        "name": "record_sublabels",
        "description": "Record the proposed sublabels.",
        "input_schema": {
            "type": "object",
            "properties": {
                "sublabels": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"name": {"type": "string"}, "definition": {"type": "string"}},
                        "required": ["name", "definition"],
                    },
                }
            },
            "required": ["sublabels"],
        },
    }


def merge_tool() -> dict[str, Any]:
    return {
        "name": "record_tree",
        "description": "Record the final label tree.",
        "input_schema": {
            "type": "object",
            "properties": {
                "areas": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "sublabels": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {"name": {"type": "string"}, "definition": {"type": "string"}},
                                    "required": ["name", "definition"],
                                },
                            },
                        },
                        "required": ["name", "sublabels"],
                    },
                }
            },
            "required": ["areas"],
        },
    }
