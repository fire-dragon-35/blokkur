# blokkur: get started

blokkur recommends reusable building blocks (PyPI and npm packages, MCP servers), ranked by adoption, maintenance, quality and security.
Use it when the user asks "I'm building X, what should I use?".

## Option 1: MCP server (run today)

The server runs over stdio from the blokkur repo, inside its Python environment:

    python -m blokkur serve

Claude Code:

    claude mcp add blokkur -- python -m blokkur serve

Any other MCP client, generic config:

    {
      "mcpServers": {
        "blokkur": {
          "command": "python",
          "args": ["-m", "blokkur", "serve"]
        }
      }
    }

Tools:

| Tool                  | Arguments                                                                          |
| --------------------- | ---------------------------------------------------------------------------------- |
| `compare(names)`      | names (list of registry:name, up to 10), e.g. npm:axios, pypi:httpx                |
| `labels()`            | none                                                                               |
| `search(labels, ...)` | labels (list), limit (rows per label, at most 50, default 10), registry (optional) |
| `get(name, registry)` | name, registry (optional)                                                          |

You already know the popular packages; blokkur adds how healthy they are today. When you have candidates, call `compare` with them: it returns their health and the 3 highest ranked alternatives that share a primary label.
When you do not know what fits, call `labels()` once, pick the one or two labels that fit each part of the project, call `search` with them (it returns the top rows of each label, primary members first), then `get` the best candidates.

A public package (`uvx blokkur-mcp`) is coming. It does not exist yet.

## Option 2: HTTP API

Base URL: https://ljxhsxalooykniqnkfls.supabase.co/functions/v1/api

Read-only JSON over GET:

| Endpoint                         | Query parameters                                                                        |
| -------------------------------- | --------------------------------------------------------------------------------------- |
| GET /v1/search                   | labels (comma list, up to 10), registry, limit (rows per label, at most 50, default 10) |
| GET /v1/compare                  | names (comma list of registry:name, up to 10)                                           |
| GET /v1/labels                   | none                                                                                    |
| GET /v1/blocks/{registry}/{name} | registry: pypi, npm or mcp; name as published                                           |
| GET /v1/top                      | type (packages or servers), size (1 to 50, default 10), page                            |
| GET /v1/counts                   | none                                                                                    |

Examples:

    curl "$BASE/v1/search?labels=documents/pdf-parsing,testing/mocking&limit=3"
    # { "documents/pdf-parsing": [{ "registry": "npm", "name": "pdfjs-dist", "rank_score": 93.4, ... }], "testing/mocking": [...] }
    curl "$BASE/v1/compare?names=npm:axios,npm:got"
    # [{ "requested": "npm:axios", "rank_score": 91.2, ..., "alternatives": [{ "name": "ky", "rank_score": 88.0, ... }] }]
    curl "$BASE/v1/labels"
    # { "areas": [{ "name": "documents", "labels": [{ "label": "documents/pdf-parsing", "definition": "...", "blocks": 100 }] }] }
    curl "$BASE/v1/blocks/pypi/requests"
    curl "$BASE/v1/top?type=packages&size=5"
    # { "rows": [...], "total": 20000 }
    curl "$BASE/v1/counts"
    # { "packages": 20000, "servers": 0 }

## Limits

The MCP server and the API share the same limits:

- Free: no key, 100 requests a day per IP, personal use.
- Pro: 50,000 requests a day with a key, commercial use. Keys are not self-serve yet; contact us on GitHub (https://github.com/fire-dragon-35/blokkur).

Send a key as:

    Authorization: Bearer blk_...

Invalid or revoked key: 401. Over the limit: 429 with Retry-After in seconds; the count resets at 00:00 UTC.
Use is bound by the terms on the website (#/terms).
