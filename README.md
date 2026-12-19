# blokkur

Insights on reusable code: PyPI and npm packages and MCP servers, all measured the same way.

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .                 # or ".[mcp]" for the agent server
```

## All signals for a package

```bash
export GITHUB_TOKEN=...   # required: repo signals come from GitHub GraphQL
python -m blokkur httpx npm:react npm:@scope/name   # PyPI is the default
```

```python
from blokkur.packages.package_service import PackageService

with PackageService() as service:
    rows = service.collect(["httpx", "npm:react", "npm:express"])   # one batch per source
    print(rows[0].summary())
```

Every package goes through the same pipeline, so every summary has the same keys,
whatever the registry. Each step runs for all packages at once, batched wherever the
API allows, and nothing is asked twice: a repo shared by many packages is looked up once.

| step | fields | source | requests |
|---|---|---|---|
| downloads | downloads past 30 days, trend (last 90 days against the 90 before) | 180 days of daily downloads from npm / pypistats.org | npm: 128 names each (scoped: 1 each); PyPI: 1 each |
| latest version | version, description | npm manifest / deps.dev + PyPI release | 1 each (PyPI 2) |
| version record | licence, published, deprecated, source repo, known vulnerabilities | deps.dev version batch | 5000 versions each |
| dependents | dependents (packages), dependent_repos | ecosyste.ms bulk lookup | 100 packages each |
| repo | stars, forks, issues, archived, last push, latest release, commits last year | GitHub GraphQL | 40 repos each |
| repo, per repo | CI pass rate, contributors | GitHub REST | 1 each |
| security | OpenSSF Scorecard and its checks | deps.dev project batch | 5000 repos each |
| coverage | coverage | Codecov public API (`CODECOV_TOKEN` optional; ignored when older than a year) | 1 each |
| severity | vulnerabilities by severity | osv.dev, cached for a week | 1 per advisory |

Known vulnerabilities are the OSV advisories deps.dev lists for that exact version; osv.dev gives
each one's severity. Scorecard comes from deps.dev's copy, so the Scorecard API is never called.
GitLab-hosted repos use the GitLab API.

Every summary has a 0–100 `raw_score` from four 0–100 parts, each stored too:

| part | weight | from |
|---|---|---|
| `adoption_score` | 35% | downloads, dependent packages, dependent repos, stars (log scale), download trend |
| `maintenance_score` | 25% | last push (1 year), latest release (2 years), commits last year, contributors, Scorecard Maintained; 0 if archived |
| `quality_score` | 15% | CI pass rate, coverage, Scorecard CI-Tests |
| `security_score` | 25% | Scorecard, vulnerabilities weighted by severity (critical 1, high 0.6, moderate 0.3, low 0.1) |

A part with n inputs, k observed with mean m, is `(k·m + (n−k)·0.5) / n`: unknown inputs count as a neutral 0.5,
so thin data pulls a part towards the middle; an input observed as bad (archived, stale, failing CI, vulnerabilities)
counts fully. "0 vulnerabilities" is observed only if deps.dev returned the release. Weights are never rescaled;
`raw_score` is null only when no adoption input is observed.
CI pass rate and coverage are bonus only: when reported they count as `max(value, 0.5)`, so reporting never scores below not reporting.
The score shown, `rank_score`, is the percentile of `raw_score` within its list (npm, PyPI or MCP servers): the best row is 100, the worst 0, ties share a value. Tiers are fixed ranges of it: 95–100 is 5, 80–95 is 4, 50–80 is 3, 20–50 is 2, below 20 is 1. `assign_scores()` computes both once per sync or rescore.
A deprecated version, or a server whose packages point at another repo, keeps 30% of its score.

`tier` (1 to 5) is set from `rank_score` by `assign_scores()` (ranges above); a null score has no tier. `python -m blokkur rescore` and `sync` run it at the end.

MCP servers go through the same steps for their packages and repository, so their rows
have all of these fields too, plus `repo_check`, `hosted`, `hosting` and `env_vars`.

## Code layout

Each feature is a folder with the same shape: a `*_contract.py` with its data types, a `*_service.py` whose methods
only orchestrate, and `internal/` with the logic as small functions. External APIs are clients in `sources/`, one
per API; Supabase is reached through repositories. Shared plumbing lives in `core/`.

| folder | what |
|---|---|
| `core/` | HTTP client with retries, cache, error report, repo URL parsing |
| `sources/` | one client per API: pypi, npm, pypistats, deps.dev, ecosyste.ms, osv.dev, GitHub, GitLab, Codecov, MCP Registry, Anthropic, Supabase |
| `packages/` | `PackageService`: downloads, facts and repo signals for PyPI and npm packages |
| `mcp/` | `MCPService`: ranks the MCP servers in the official MCP Registry, using the package service |
| `labels/` | `TreeService` designs the label tree (`tree.json`) with Opus; `LabelService` labels every row from it with Haiku through the Batches API |
| `evals/` | the gold questions and the agent eval (recall per model) |
| `store/` | `StoreRepository`: writes to Supabase with the service key |
| `search/` | `SearchService`, its anon-key repository and the MCP server for agents |
| `cli.py` | the `blokkur` command |

| source | client | key needed |
|---|---|---|
| pypi.org | `sources/pypi_client.py` | no |
| pypistats.org | `sources/pypistats_client.py` | no |
| api.npmjs.org, registry.npmjs.org | `sources/npm_client.py` | no |
| deps.dev | `sources/depsdev_client.py` | no |
| ecosyste.ms, CC BY-SA 4.0 | `sources/ecosystems_client.py` | no |
| GitHub | `sources/github_client.py` | `GITHUB_TOKEN` |
| GitLab | `sources/gitlab_client.py` | optional `GITLAB_TOKEN` |
| Codecov | `sources/codecov_client.py` | `CODECOV_TOKEN` optional, anonymous without it |
| official MCP Registry | `sources/mcp_registry_client.py` | no |
| osv.dev | `sources/osv_client.py` | no |
| Anthropic | `sources/anthropic_client.py` | `ANTHROPIC_API_KEY` |

Notes:
- Dependents come from ecosyste.ms, counted per package. deps.dev only counts them per version, so a fresh release
  showed almost none. ecosyste.ms data is CC BY-SA 4.0: credit it, and what is built from it is shared alike.
- Codecov only has data for projects that upload coverage to it; a 404 means unknown, not untested.

If one source fails, its fields are `None` and the reason is in `errors`.
CI and Scorecard are self-reported signals: they show tests exist and pass, not that they are good.
PyPI has no ratings or reviews; those would need to be blokkur's own.

## Save to Supabase, and the web app

```bash
export SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=...    # server-side only
python -m blokkur sync --file packages.txt               # packages from the file, plus every MCP server
python -m blokkur sync httpx npm:react --no-mcp          # just these packages
```

`sync` upserts every summary into the `packages` and `mcp_servers` tables (schema in `web/supabase/migrations`).
`python -m blokkur nightly` refreshes everything on the laptop (see below). The web app in `web/` reads those tables; see `web/README.md`.

## Labels

Labels are designed for agents asking "what do I need?", not taken from GitHub topics. `blokkur tree` gives Opus the registry,
name and description of every package and MCP server in chunks, asks for sublabels named after needs
(`testing/mocking`, `security/password-hashing`), and merges the proposals in a final pass into `src/blokkur/labels/tree.json`:
areas with sublabels and one definition each. `blokkur label` then gives every row 1 to 3 primary sublabels (what it is mainly for)
and up to 3 secondary ones, chosen only from the tree (strict tool schema with the sublabels as an enum), plus the products it
works with (`integrates_with`) and a `kind`. Sublabels that fewer than 10 rows carry as primary are dropped from the tree and
those rows relabelled. The evidence is name and description; READMEs are not stored. `blokkur label --load FILE` saves labels written earlier with `--out`, without LLM calls.

```bash
python -m blokkur tree --estimate                  # cost estimate; the run stops above --budget
python -m blokkur tree                             # design the tree -> src/blokkur/labels/tree.json
python -m blokkur label --dry-run --limit 50       # synchronous, prints the labels, saves nothing
python -m blokkur label                            # Message Batches API (half price), saves to Supabase
python -m blokkur label --out labels.jsonl         # same, to a file (no migration needed)
python -m blokkur eval [--labels labels.jsonl]     # recall of evals/search.json, per model
```

A row is relabelled only when its label hash (tree version, name, description, tools) changed. The label model is the latest Haiku
unless `BLOKKUR_LABEL_MODEL` says otherwise. `eval` gives a model (Haiku and Sonnet) the full `labels()` output and each question, lets it call `search` the way an agent
would (more than once if it wants) and scores the share of expected packages among everything returned.

## For agents: the blokkur MCP server

Agents ask blokkur "I'm building X, what should I use?" through four read-only tools: `compare` (names the agent already
has in mind: their health and the 3 highest ranked alternatives sharing a primary label), `labels` (every area and need with its
definition and member count), `search` (labels, `limit`, optional `registry`: the top rows of each label by score, primary members
first) and `get` (everything about one package or server). The agent picks the labels; blokkur does not guess from words.

```bash
pip install "blokkur[mcp]"
export BLOKKUR_SUPABASE_URL=https://<project>.supabase.co
export BLOKKUR_SUPABASE_ANON_KEY=...    # the public anon key, read only
python -m blokkur serve                 # MCP over stdio
```

Claude Code: `claude mcp add blokkur -e BLOKKUR_SUPABASE_URL=... -e BLOKKUR_SUPABASE_ANON_KEY=... -- python -m blokkur serve`.

Search runs in Postgres (`search_blocks`, migration `20261217180000_search.sql`). It returns items with any of the
given labels: primary matches first, then the other matches, then by `rank_score` (migration `20261219110000_search_blocks_primary.sql`).

`labels_overview()` (migration `20261219150000_labels_compare.sql`) returns the areas with each label's definition and member count.
`compare_blocks(names)` returns, per name, its row and the 3 highest ranked rows that share a primary label. The API mirrors the tools:
`GET /v1/labels`, `GET /v1/search?labels=a,b&limit=10` (one list per label) and `GET /v1/compare?names=npm:axios,npm:got`.

## Best MCP servers to build with

```bash
python -m blokkur mcp --top 20                  # every server in the registry, table shows the best 20
python -m blokkur mcp --search postgres --hosted
python -m blokkur mcp --json > mcp.json         # every server, every field
python -m blokkur refill --mcp                  # env_vars and hosting from the registry alone
python -m blokkur discover --mcp 5000 --out mcp-top.txt   # top servers by package downloads, then stars
python -m blokkur sync --mcp-file mcp-top.txt --batch 250 --skip-fresh 24 > log/mcp-sync.log 2>&1
python -m blokkur rescore --all                 # scores and tiers from stored data, no API calls
```

Long runs log progress to stdout; send it to a file in `log/` (git-ignored).

The list of servers comes from the official MCP Registry. It supplies each server's npm and PyPI
packages (so it gets the same package facts as any package), `hosting` (`remote` when the server
JSON has `remotes`, else `local`) and the keys it needs (`env_vars`: the required `environmentVariables`).

All servers go through the package and repo steps above together, so 1000 servers
cost about 25 GraphQL requests, 1 deps.dev version batch and 1 Scorecard batch, plus 2 REST
calls a repo (CI, contributors) and 1 ecosyste.ms request per 100 packages for dependents. Each gets a 0–100
`rank_score` from the same four parts. Every listed server is inspected; `--scan N` keeps
only the N most downloaded, for a quick look.

Nothing is skipped on rate limits: npm, pypistats and GitHub are waited out and retried. A count
that still fails is reported in that row's `errors`.

The `repo_check` compares the repo a server claims with the repo its npm or PyPI package declares:
`verified` means they match, `mismatch` means the package points elsewhere (its stars may be
borrowed, so it keeps only 30% of its score), `unknown` means there was nothing to compare.
Download counts and registry matches are cached for 24 hours in `~/.cache/blokkur`, so repeat
runs skip them; `--fresh` ignores the cache.

## Nightly refresh

`python -m blokkur nightly` syncs `packages-top.txt` and `mcp-top.txt` (skipping rows fresher than 20 hours), rescores, assigns tiers and relabels changed rows (skipped if the estimate is over $5). It logs to `log/nightly-YYYY-MM-DD.log` and holds `log/nightly.lock`. Install the timer (01:00 local time):

```
mkdir -p ~/.config/systemd/user && cp deploy/blokkur-nightly.* ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now blokkur-nightly.timer
loginctl enable-linger $USER   # run even when logged out
```
