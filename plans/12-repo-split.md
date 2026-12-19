# Plan 12: split into an open MCP server and a private engine

Goal, like Context7: the MCP server is open source (new public repo); the data pipeline, scoring, ranking and web app (our IP) stay in this repo, made private. Agents install the open MCP; it reads ranked data through a public, read-only API.

## Facts to know first

- `github.com/fire-dragon-35/blokkur` is **public** today under **Apache-2.0**, and commit `ad5bc02` already contains the whole pipeline and scoring. That code is open source for good: anyone who got it may keep using it. The split protects everything from now on, not the past. (0 stars, 0 forks so far.)
- The MCP server is small: `src/blokkur/search/` (~150 lines) plus `labels/labels.toml` and `topics/` vocabulary. It reads Supabase directly with the publishable key through `search_blocks`.
- The web app reads the same data with the same publishable key, so the ranked data itself is public by design; the IP is how it is made.

## Approach (Anton, 18 Dec 2026)

Keep this repo as the private engine; create a new public repo for the MCP only. No history rewrite needed.

## Decided

- Public repo: `blokkur-mcp`. The web app stays here (private).
- The nightly sync runs on Anton's laptop at first (cron or a systemd timer; needs plan 05 so the CLI loads `.env`); the GitHub Actions schedule is removed.
- The MCP talks to the blokkur API (plan 13), never to Supabase directly. Do plan 13 before step 3's client.

## Steps

1. **Wait** until the running sync has finished (it runs from this repo).
2. **Secrets check** of the full history (`git log -p` for key patterns, `.env`, tokens). Stop and report if any; a leaked key must be rotated whatever the visibility.
3. **New public repo** `fire-dragon-35/blokkur-mcp` (Anton creates it or confirms the `gh repo create`), fresh history, Apache-2.0:
   - the MCP server from `src/blokkur/search/` as package `blokkur-mcp` (runnable with `uvx blokkur-mcp`), a small client for the blokkur API (plan 13), optional `BLOKKUR_API_KEY`;
   - the label vocabulary fetched from the database, not copied in, so the private engine stays its only owner;
   - README like Context7's: what it does, install for Claude Code, Cursor and others, an example prompt, a link to the website. Never mentions internals;
   - tests for the client and the three tools.
4. **This repo:** remove `src/blokkur/search/` once the public package works (the engine keeps nothing the MCP needs); README says the MCP lives in `blokkur-mcp`. LICENSE: proprietary (all rights reserved) from now on.
5. **Make this repo private** (Anton, in GitHub settings, after step 3 is pushed). Note: commit `ad5bc02` was public under Apache-2.0; anyone who copied it may keep using it. 0 forks so far.

## Checks

- Public repo: `uvx` install from a clean venv, the three tools answer against the live database, tests pass, no engine code left (`grep` for `rank_score.py`, `sources/`).
- This repo: `python -m blokkur sync --file packages.txt` (small file) and `cd web && npx -y pnpm@latest check` pass.

## Done when

Both repos pass checks, the MCP works from a clean install. No git push or repo creation without Anton's yes in this plan's decisions. Report in `plans/12-report.md`.
