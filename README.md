# blokkur

Insights on reusable code: PyPI and npm packages and MCP servers, all measured the same way.

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .                 # or ".[bigquery]" for BigQuery
```

## PyPI client

```python
from blokkur import PyPIClient

with PyPIClient() as pypi:
    p = pypi.get_project("httpx")
    print(p.name, p.version, p.license)
    print(p.github_repo)            # "encode/httpx"
    print(p.first_release, p.latest_upload)
    print(len(p.releases), "versions,", len(p.vulnerabilities), "known vulns")

    old = pypi.get_release("httpx", "0.27.0")
    names = pypi.list_project_names()   # every project on PyPI (~750k)
```

Retries 429/5xx and connection errors with backoff and honours `Retry-After`.
Errors: `NotFoundError`, `RateLimitError`, `PyPIServerError`, all subclasses of `PyPIError`.

## All signals for a package

```bash
export GITHUB_TOKEN=...   # recommended: GitHub GraphQL batches need it (otherwise 3 REST calls a repo, 60/hour)
python -m blokkur httpx npm:react npm:@scope/name   # PyPI is the default
```

```python
from blokkur import Collector

with Collector() as c:
    rows = c.collect_many(["httpx", "npm:react", "npm:express"])   # one batch per source
    print(rows[0].summary())
```

Every package goes through the same pipeline, so every summary has the same keys,
whatever the registry. Each step runs for all packages at once, batched wherever the
API allows, and nothing is asked twice: a repo shared by many packages is looked up once.

| step | fields | source | requests |
|---|---|---|---|
| downloads | downloads | npm / pypistats.org | npm: 128 names each (scoped: 1 each); PyPI: 1 each |
| latest version | version, description | npm manifest / deps.dev + PyPI release | 1 each (PyPI 2) |
| version record | licence, published, deprecated, source repo, known vulnerabilities | deps.dev version batch | 5000 versions each |
| dependents | dependents | deps.dev | 1 each (no batch exists) |
| repo | stars, forks, issues, archived, last push, latest release, commits last year | GitHub GraphQL | 40 repos each |
| repo, per repo | CI pass rate, contributors | GitHub REST | 1 each |
| security | OpenSSF Scorecard and its checks | deps.dev project batch | 5000 repos each |
| coverage | coverage | Codecov, when `CODECOV_TOKEN` is set | 1 each |

Known vulnerabilities are the OSV advisories deps.dev lists for that exact version, and
Scorecard comes from deps.dev's copy, so OSV and the Scorecard API are never called separately.
GitLab-hosted repos use the GitLab API.

Every summary has a 0–100 `rank_score` (50% popularity from stars and downloads on a log scale, 20% Scorecard,
10% CI, 20% freshness): an ordering aid, not the final blokkur score.

MCP servers go through the same steps for their packages and repository, so their rows
have all of these fields too, plus `repo_check`, `hosted` and Glama's fields, and tool quality in their `rank_score`.

All clients:

| signal | source | module | key needed |
|---|---|---|---|
| metadata, releases, vulnerabilities | pypi.org | `pypi.py` | no |
| downloads (day/week/month, daily history) | pypistats.org | `pypistats.py` | no |
| versions and advisories, Scorecard (both batched, 5000 a request), dependents | deps.dev | `depsdev.py` | no |
| stars, forks, issues, releases, commits (GraphQL, 40 repos a request), CI, contributors | GitHub API | `github.py` | `GITHUB_TOKEN` for GraphQL |
| the same for GitLab-hosted projects | GitLab API | `gitlab.py` | optional `GITLAB_TOKEN` |
| test coverage | Codecov | `codecov.py` | `CODECOV_TOKEN` |
| full download history, top projects | BigQuery | `bigquery.py` | Google Cloud project |
| packages of each MCP server | official MCP Registry | `mcpregistry.py` | no |
| the MCP server list, their tools, tool quality, hosting | Glama MCP API | `glama.py` | `GLAMA_API_KEY` |
| npm downloads (128 a request) | api.npmjs.org | `npm.py` | no |
| downloads for many packages, cached | npm + pypistats | `downloads.py` | no |

`Collector` uses pypi.org, pypistats, npm, deps.dev, GitHub, GitLab and Codecov. BigQuery costs quota, so it is only called on purpose:

```python
from blokkur.bigquery import PyPIBigQuery   # pip install -e ".[bigquery]"

bq = PyPIBigQuery(project="my-gcp-project", max_gb=50)
bq.downloads("httpx", days=30)
```

Every BigQuery query filters by date and is dry-run first; it refuses to run if it would scan more than `max_gb`.
Set a budget alert in your Google Cloud project too.

Notes:
- deps.dev's dependents endpoint is deprecated and stops working on 20 May 2027.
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
`.github/workflows/sync.yml` runs it nightly. The web app in `web/` reads those tables; see `web/README.md`.

## Labels

Every package and MCP server gets 1 to 5 labels from a fixed set (`src/blokkur/labels.toml`, e.g. `agents/mcp-tooling`,
`documents/pdf`, `web/http-client`), the products it works with (`integrates_with`: slack, postgres, ...) and a `kind`.
Agents can then filter by labels instead of guessing keywords.

```bash
export ANTHROPIC_API_KEY=...
python -m blokkur label --eval evals/labels.json    # test run: label 100 known items and score them
python -m blokkur label --dry-run --limit 50        # label what is in Supabase and print it
python -m blokkur label                             # label and save
```

The labeller sends 20 items per request with the label set cached, and only relabels an item when its description,
tools or the label set changed. The model is the latest Haiku unless `BLOKKUR_LABEL_MODEL` says otherwise.
`evals/labels.json` holds 100 real items with hand-checked labels; change the label set, rerun the eval, compare.

## Best MCP servers to build with

```bash
export GLAMA_API_KEY=...                        # required: the list comes from Glama
python -m blokkur mcp --top 20                  # every server Glama lists, table shows the best 20
python -m blokkur mcp --search postgres --hosted
python -m blokkur mcp --json > mcp.json         # every server, every field
```

The list of servers comes from [Glama](https://glama.ai), at most 1000 (its API stops there),
deduped by GitHub repo. Glama supplies what each server does: its tools (`tools`, `tool_count`),
a 0–5 `tool_quality` score for the tool definitions, `hosting`, `official`, the environment
variables it needs (`env_vars`) and its `glama_url`.

Each listed server is then matched to its official MCP Registry entry by GitHub repo
(`in_registry`). That reads the whole registry once (about 800 pages); matches are cached
for 24 hours. The registry supplies its npm and PyPI packages, so it gets npm or PyPI downloads and the same package facts as any package. Servers not in the
registry keep Glama's data and their repo's signals, but have no packages or downloads.

Then all servers go through the package and repo steps above together, so 1000 servers
cost about 25 GraphQL requests, 1 deps.dev version batch and 1 Scorecard batch, plus 2 REST
calls a repo (CI, contributors) and 1 per package for dependents. Each gets a 0–100
`rank_score` (40% popularity, 20% Scorecard, 10% CI, 20% freshness, 10% tool quality): an
ordering aid, not the final blokkur score. Every listed server is inspected; `--scan N` keeps
only the N most downloaded, for a quick look.

Nothing is skipped on rate limits: npm, pypistats and GitHub are waited out and retried. A count
that still fails is reported in that row's `errors`.

The `repo_check` compares the repo a server claims with the repo its npm or PyPI package declares:
`verified` means they match, `mismatch` means the package points elsewhere (its stars may be
borrowed, so it keeps only 30% of its score), `unknown` means there was nothing to compare.
Download counts and registry matches are cached for 24 hours in `~/.cache/blokkur`, so repeat
runs skip them; `--fresh` ignores the cache.

Glama's data is under its API Data License: anything that shows it must credit Glama with a
followed link to https://glama.ai and link each server to its `glama_url`. The CLI table does both.
