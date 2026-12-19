# blokkur: context for Claude Code

blokkur recommends reusable building blocks (PyPI and npm packages, MCP servers) to agents:
"I'm building X, what should I use?". Owner: Anton (GitHub fire-dragon-35), Stockholm.

## How we work

- The planner (Opus) writes plans in `plans/NN-name.md` and reviews results. The `worker` subagent (Sonnet) carries them out.
- Answers to Anton: short (at most ~400 characters), honest before kind, say it first if he's wrong, lower case, English.
- Never commit, push or run git write commands unless asked. Never print or write API keys. Keys live in `~/.config/blokkur/.env`.

## Code rules

- Python (`src/blokkur`, Python ≥ 3.11): minimal, object oriented, fast, no comments, no new tests.
  Layout: `core/`, `sources/` (one client per API), and features (`packages/`, `mcp/`, `labels/`, `topics/`, `search/`, `store/`), each with a contract, a service and `internal/`.
- Web (`web/`, React 19, Vite, our own `src/ui` layer): has tests. Check with `cd web && npx -y pnpm@latest check`.
- No made-up data. Labels are designed by an LLM (plan 16), but every label must be grounded in our data (enough packages carry it) and measured with `python -m blokkur eval`. No "patch fixes": fix the cause.
- `DESIGN.md` is the locked UI spec (rows: §7). Every number has two decimals (`14.20k`, `100.00%`), except scores and counts under 1,000. No clicks, hovers or detail pages: every value is visible in the row.

## Data

- Supabase project `ljxhsxalooykniqnkfls` (Stockholm, free plan, 500 MB). Migrations: `web/supabase/migrations`; push with `supabase db push --remote=ljxhsxalooykniqnkfls`.
- Sources: PyPI, npm, pypistats, deps.dev (versions, advisories, Scorecard), osv.dev (severity), ecosyste.ms (dependents, CC BY-SA 4.0), GitHub (GraphQL plus REST), GitLab, the official MCP Registry (servers, env vars, remotes), Anthropic (labels). No Codecov or GitLab token.
- Score (`packages/internal/rank_score.py`): 35% adoption, 25% maintenance, 15% quality, 25% security; missing inputs count as neutral 0.5; coverage and CI are bonus only; the shown score and sub-scores are percentiles of `raw_score` within each list (npm, PyPI, MCP), tiers are fixed ranges of the score. README.md documents the formula; keep the two in sync.
- Sync: `python -m blokkur nightly` refreshes everything (moving to Azure, plan 33); `python -m blokkur sync --file packages.txt` for a few names (venv in `.venv`). Every long run logs progress (phase, done/total, rate, ETA) at least once a minute, unbuffered, via the shared helper in `core/`, to a file in `log/`.

## Status and next steps

Full current state: `plans/handover.md`.

- Done: 20k packages and 5k MCP servers synced; Glama removed (plan 24); server adoption profile (23); LLM-designed label tree, 561 sublabels, all rows labelled (16); label-only search, `labels`/`search`/`compare` tools, no embeddings (26); missing data shrinks to neutral (28); shown score, sub-scores and tiers are percentiles per list (29, 32); Codecov anonymous; new landing demo (31).
- Next: plan 33 (Azure refresh, design in `assets/refresh_architecture.html`), plan 04 approval, dedupe MCP servers, plan 12 (public `blokkur-mcp` repo), plan 13 rest (site key, website on the API, lock-down after the Cloudflare deploy).
