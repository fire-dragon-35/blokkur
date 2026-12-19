# 33: cloud refresh on Azure

Anton (19 Dec 2026): no laptop timer. The refresh runs in Azure and keeps 25k+ rows fresh.
Design: `assets/refresh_architecture.html` (read it first). This plan builds the code and the infrastructure files. The worker deploys nothing: Anton does that after review.

## Principle

Refresh each signal as often as it changes, in bulk where the API allows. Supabase stays the only store. No queue: the `dirty` flag is the queue. Every job is idempotent and resumable: it writes its `*_at` per row, and a rerun skips fresh rows.

## Jobs (one image, one CLI, five schedules, all UTC)

| Job | When | Command | Does |
|---|---|---|---|
| feeds | hourly | `blokkur feeds` | npm `_changes` since the stored seq, PyPI changelog since the stored serial; sets `dirty = true` on tracked rows that changed; stores the cursor in `feed_cursor` |
| daily | 03:00 | `blokkur refresh --signal repos\|downloads\|advisories` (3 jobs) | repos: GitHub GraphQL, 100 repos per query; downloads: npm bulk (unscoped names, 128 per call), scoped one at a time, pypistats per name; advisories: osv.dev `querybatch` |
| changed | 05:00 | `blokkur refresh --changed --registry npm\|pypi\|mcp` | only `dirty` rows: versions, metadata, dependencies, deps.dev; clears `dirty`, sets `changed_at` |
| weekly | Sun 02:00 | `blokkur weekly` | Scorecard, Codecov, relabel rows whose `labels_hash` changed (Batches, existing budget guard), rebuild top-N lists (new entrants marked `dirty`), MCP Registry listing |
| score | 07:00 | `blokkur rescore --all` | stored data only, then `assign_scores()` once |

## Steps

1. **Migration** (new file in `web/supabase/migrations/`, not pushed):
   - table `feed_cursor (source text primary key, cursor text not null, updated_at timestamptz not null default now())`
   - on `packages` and `mcp_servers`: `dirty boolean not null default false`, `daily_at`, `changed_at`, `weekly_at timestamptz`
   - partial index `where dirty` on each table
2. **Sources:** add what's missing, one client per API, through `core/http_client.py` and the shared limiter:
   - npm `_changes` (replicate.npmjs.com, `since=seq`, stream in pages) and PyPI changelog (XML-RPC `changelog_since_serial` or the JSON `/simple` serial, whichever is documented and works; report which)
   - GitHub GraphQL batch query of 100 repos (reuse the existing GitHub client if it already batches)
   - npm bulk downloads, osv `querybatch`
3. **Feature `refresh/`** (`refresh_contract.py`, `refresh_service.py`, `internal/`): one class per job from the table. Each selects its rows by `*_at` (older than its cadence) or `dirty`, works in batches, writes in batches, logs through `core/progress.py`. Reuse the existing sync, label, discovery and score code; move code, don't copy it. Delete what the split leaves unused.
4. **CLI:** add `feeds`, `refresh`, `weekly`. `nightly` becomes the local wrapper running `feeds`, the three daily signals, `changed` per registry, then `rescore`, through `NightlyService` (`weekly` only with `--weekly`). `sync --file` stays for single names.
5. **Logs:** progress goes to stdout unbuffered (Container Apps captures it) and, when `BLOKKUR_LOG_BLOB` is set, also to a blob per job and day. Locally, `log/` as now.
6. **Container:** `Dockerfile` at the repo root: `python:3.12-slim`, install the package, non-root user, entrypoint `python -u -m blokkur`. Image under 250 MB. Add `.dockerignore` (web, log, .venv, plans, assets).
7. **Infra** in `deploy/azure/`: `main.bicep` with a Container Apps environment (consumption), the five jobs above (cron, replica timeout and retry limit per job), Key Vault with GitHub, Anthropic and Supabase secrets referenced by the jobs, a storage account for the logs. Image from GHCR (`ghcr.io/fire-dragon-35/blokkur`). Region Sweden Central. No Log Analytics. `deploy/azure/README.md`: the deploy commands, 10 lines or fewer.
8. **CI:** `.github/workflows/image.yml` builds and pushes the image to GHCR on push to `main`. Nothing else.
9. **Remove** `deploy/blokkur-nightly.service` and `.timer` and note it in the report (Anton disables the timer: `systemctl --user disable --now blokkur-nightly.timer`).
10. **Monitoring** (no Grafana, no Datadog):
    - migration: table `runs (id bigserial primary key, job text not null, started_at timestamptz not null, finished_at timestamptz, rows int, errors int, ok boolean)`, index on `(job, started_at desc)`, keep 90 days (delete older rows in the score job)
    - every job inserts a row at start and updates it at the end, from one place (a `RunLog` context manager in `core/`), also when it fails
    - `blokkur status`: one line per job: last start, duration, rows, errors, and `ok`, `FAILED` or `LATE` (no finished run within 2× its cadence)
    - healthchecks.io: when `HEALTHCHECK_<JOB>_URL` is set, the job pings `<url>/start` at start, `<url>` on success and `<url>/fail` on failure, through `core/http_client.py`. A failed ping never fails the job. Put the URLs in Key Vault and the Bicep env.
11. **Docs:** README's sync section and CLAUDE.md's "Sync" line describe the jobs in one line each.

## Checks

- Python compiles and imports; `ruff check src` clean.
- `blokkur status` after the local runs shows one row per job run, and a forced failure (bad `--registry`) shows `FAILED`.
- `docker build .` succeeds; image size reported; `docker run --rm <image> --help` lists the new commands.
- `az bicep build --file deploy/azure/main.bicep` passes (skip with a note if `az` is missing).
- Local real runs against live Supabase, small: `blokkur feeds` (report changes found and the cursor), `blokkur refresh --signal repos --limit 200` (time and GraphQL points used), `--signal downloads --limit 200`, `--signal advisories --limit 200`, `refresh --changed --registry npm --limit 50`. These write to live rows, which is fine: they are normal refreshes. The migration must be pushed first: stop and ask the planner if it isn't.
- Measure pypistats: 200 calls, rate and 429s; give the time for all PyPI rows. If a full pass would take over 2 h, say so.

## Don't

- deploy, push the migration, or create Azure resources
- change the score formula, labels or web app
- add a queue, a second store or a scheduler besides Container Apps cron

## Done when

Checks pass, and `plans/33-report.md` (15 lines max) has: files changed, image size, run times and numbers from the checks, estimated time per job at full size, the `blokkur status` output, the PyPI changelog source chosen, and the deploy steps left for Anton.
