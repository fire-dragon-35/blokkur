# Handover (19 Dec 2026)

For a fresh planner agent. Read CLAUDE.md first for the rules.

## Roles and rules

- You plan and review (Opus). Write `plans/NN-name.md`, run them with the `worker` subagent, check its report against the data yourself, and keep CLAUDE.md current.
- Anton wants short, honest answers in lower case. He dislikes fluff, in your writing and in the UI.
- These need Anton's explicit yes, each time:
  - every `supabase db push` (dry-run first, then `--yes`)
  - every `supabase functions deploy api`
  - all git write commands
- Never print keys. They live in `~/.config/blokkur/.env` and load through `core/env_file.py`.
- No patch fixes: fix the cause. No made-up data.
- Anton will never hand-review data or test sets, so automate validation.
- Workers sometimes write migrations against stale function bodies. Before a push, check that every `create or replace function` builds on the latest pushed version.
- Leftover worker agents can stay "waiting on background work": stop them with TaskStop when their report is in.
- The laptop has 7.5 GB of RAM: stream and batch. Every long run logs progress through `core/progress.py`.

## Product now

- **Data:**
  - 20,000 packages: the top 10k by downloads on each of npm and PyPI.
  - 5,000 MCP servers: the top 5k of about 98k in the official MCP Registry, by package downloads, then stars.
  - All are in Supabase `ljxhsxalooykniqnkfls`.
- **Score:** `src/blokkur/packages/internal/rank_score.py`
  - 0.35 adoption + 0.25 maintenance + 0.25 security + 0.15 quality.
  - Missing inputs shrink towards a neutral 0.5 (plan 28).
  - Servers have their own adoption profile: downloads, stars and trend (plan 23).
  - A single 70% penalty applies to deprecated packages and to repo-mismatch servers.
  - The formula's output is stored as `raw_score`. The shown `rank_score` is its percentile within the list (npm, PyPI, MCP), and the tiers are fixed ranges of it: ≥95, ≥80, ≥50, ≥20 (plan 32).
  - The sub-scores (adoption, maintenance, security, quality) are also percentiles within the list. `assign_scores()` sets everything, after every rescore and sync.
  - Coverage and CI pass rate are bonus only, `max(x, 1/2)`. Codecov is on through its anonymous public API (no token): about 15% of repos have fresh coverage, and coverage older than 365 days is ignored.
  - `python -m blokkur rescore --all|--packages|--mcp` recomputes from stored data with no API calls.
- **Labels:**
  - A tree designed by an LLM: `src/blokkur/labels/tree.json`, 39 areas and 561 sublabels (plan 16).
  - Every row has `labels` and `primary_labels`, loaded into Supabase.
  - The definitions are in the `label_definitions` table. If `tree.json` changes, it needs a new migration.
- **Search:** no embeddings and no server-side picker (Anton's decision).
  - The user's agent calls `labels()`, picks labels itself and calls `search(labels, limit)`, which returns the top N per label by score.
  - `compare(names)` returns the named rows plus the 3 best that share a primary label.
  - The REST API mirrors these: `/v1/labels`, `/v1/search?labels=`, `/v1/compare`, `/v1/blocks/...` and `/v1/top`.
- **Eval:** `python -m blokkur eval` runs a stand-in agent (Haiku and Sonnet) over 59 questions in `evals/search.json` and measures recall.
  - Latest: Haiku 63.21%, Sonnet 64.25%.
  - Worst questions: Excel, terminal colours, OAuth2, scraping, LLM SDKs and Postgres drivers.
- **Glama:** fully removed, because its terms forbid competing products. Needed keys (`env_vars`) and `hosting` (remote or local) come from the MCP Registry.
- **Web:** React 19 + Vite with its own `web/src/ui` layer.
  - Navigation: Packages, MCP servers, How it works.
  - Pricing is on the landing page: Free has no key and 100 requests a day; Pro is $19 a month (a placeholder) for 50,000 a day.
  - How it works shows only the score formula, the tiers, the helpers (log, age, clamp) and the components. Anton: labels, search, sync and limits stay off the site; they are the moat. Keep the maths concise, for engineers, with no fluff.
  - The landing demo has 7 scenarios (`agent-scenarios.ts`) on current labels, and a full-stack scene (next, auth, ORM, payments, plus an MCP server). It shows only rows at tier 3 or higher, deduped by repo, 5 rows per scene. The typing takes 0.9s per question on `requestAnimationFrame`.
  - Check with `cd web && npx -y pnpm@latest check`.

## In flight

- Nothing is running. Pushed on 19 Dec 2026: `20261219180000_search_blocks_repo`, `20261219190000_relative_score` and `20261219200000_percentile_pillars`, with a full rescore. The API needed no redeploy.
- Nothing is committed: the last commit is `ad5bc02`, and Anton decides when to commit.

## Next, roughly in order

1. **Plan 33, cloud refresh on Azure.** Anton doesn't want the laptop timer. The design is in `assets/refresh_architecture.html`:
   - Container Apps Jobs
   - an hourly change feed that marks rows dirty
   - a daily bulk pass: GitHub GraphQL (100 repos a query), downloads, osv batch
   - a pass over changed rows only, one job per registry
   - a weekly pass: Scorecard, Codecov, labels and top-N
   - a final score step
   Write the plan from that design. `blokkur nightly` (plan 30) already exists and becomes the local wrapper.
2. **Plan 04, more registries:** the research is done (`plans/04-report.md`). Anton still has to approve; the suggestion is cargo, nuget and rubygems first. Read their terms properly before building.
3. **Duplicate MCP servers:** dedupe by package or repo. For example, `io.github.morluto/rea` and `server-filesystem` have identical sub-scores, and `rea` sits in the top 5.
4. **Labels:** `@azure/core-auth` is labelled `auth/auth-frameworks`, which is wrong.
5. **Plan 12:** a public `blokkur-mcp` repo (`uvx blokkur-mcp`); this repo stays private.
6. **Plan 13, the rest:**
   - Anton creates the site key with `blokkur keys`.
   - Point the website at the API.
   - After the Cloudflare deploy, apply the lock-down `web/supabase/pending/20261218210000_close_anon.sql`.
7. **Cleanup:**
   - README: one line that the sub-scores are percentiles.
   - `START.md` and `labels.jsonl` still mention Glama.
8. **Later:**
   - tool lists for servers
   - a contact email
   - a lawyer's check of the Terms

## Where to look

- Plan reports: `plans/NN-report.md` (16, 23 to 32, 04).
- Logs from long runs are in `log/` (git-ignored).
- Supabase:
  - queries: `cd web && npx -y supabase db query --remote=ljxhsxalooykniqnkfls --read-only "..."`
  - service-role calls: load `EnvFile` in Python, never print it
- API: `https://ljxhsxalooykniqnkfls.supabase.co/functions/v1/api`.
