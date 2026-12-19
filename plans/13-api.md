# Plan 13: the blokkur API (the only door to the data)

Goal: one read-only HTTP API serves the ranked data to the open MCP (`blokkur-mcp`) and the website. It is built so API keys can be sold later: every request is tied to a key (or the anonymous tier), counted and rate limited.

## Why the database must close

Today `packages` and `mcp_servers` have `public_read` policies for `anon`, and the publishable key is in the website, so anyone can read every row straight from Supabase. Nobody would pay for a key while that is open. After this plan, the API is the only reader.

## Shape

- **Where:** Supabase Edge Functions (no new hosting, free tier covers the start, same project). One function `api` with routes:
  - `GET /v1/search?labels=a,b&integrates_with=&kind=&registry=&limit=&offset=` (wraps `search_blocks`)
  - `GET /v1/labels[?area=]`
  - `GET /v1/blocks/{registry}/{name}` (one package or server, all public fields)
  - `GET /v1/top?type=packages|servers&page=&size=` and `GET /v1/counts` (what the website needs)
- **Keys:** header `Authorization: Bearer blk_...`. Table `api_keys` (id, owner email, name, `key_hash` sha-256, tier, created_at, revoked_at); the key is shown once, only its hash is stored. Table `api_usage` (key id or `anon`, day, count). A `create-key` CLI command in the engine (no web UI yet).
- **Tiers:** `anon` (no key, by IP, small daily limit: e.g. 100 requests), `pro` (key, 50,000/day; plan 22 removed the free key tier). Limits in one config table, not in code. Over the limit: `429` with `Retry-After`.
- **Responses:** JSON, stable field names, `Cache-Control` for public GETs, CORS for the website's origin only on the anonymous tier.
- **Website:** reads through the API too (a site key with its own tier), never directly from tables.
- **Lock down:** a migration drops the `anon` read policies on `packages` and `mcp_servers` and revokes `search_blocks` from `anon`; the function uses the service role inside Supabase only.

## Steps

1. Migration: `api_keys`, `api_usage`, `api_tiers`, drop anon policies and grants (applied last, after the website and MCP use the API).
2. Edge Function `api` (TypeScript/Deno) with the routes, key check, usage count and limits; tests with Deno's test runner against a local Supabase (`supabase start`).
3. Engine CLI: `python -m blokkur key create --email x --tier free` prints the key once; `key revoke`.
4. Website: `data/blocks-repository.ts` calls the API instead of tables; tests updated.
5. `blokkur-mcp` (plan 12) calls the API; optional `BLOKKUR_API_KEY` env var, anonymous tier without it.
6. Deploy the function (`supabase functions deploy api`, Anton confirms), then push the lock-down migration (Anton confirms).
7. README of the API (in `blokkur-mcp`'s README: endpoints, auth, limits).

## Not in this plan

Payments (Stripe), a sign-up page and a key dashboard: later, when the limits are known.

## Checks

Function tests pass; with the lock-down live, a direct `anon` read of `packages` fails while the website and `uvx blokkur-mcp` still work; the 101st anonymous request in a day gets `429`; a revoked key gets `401`.

## Done when

Website and MCP read only through the API, the tables are closed to `anon`, limits work. No deploy or migration push without Anton's yes. Report in `plans/13-report.md`.

## Deploy decisions (Anton, 18 Dec 2026)

- Website: Cloudflare (Pages), domain most likely `blokkur.com` (not bought yet).
- `API_ALLOWED_ORIGIN`: `http://localhost:5173` now; add `https://blokkur.com` (and the Pages preview domain) when the site is deployed.
- The lock-down migration waits until the deployed website reads through the API.
- 18 Dec 2026: `20261218200000_api.sql` pushed and function `api` deployed (live: counts, search, top answer; bad key gets 401). The lock-down migration waits in `web/supabase/pending/` so `db push` cannot apply it by accident; move it back into `migrations/` only when it should go live.
