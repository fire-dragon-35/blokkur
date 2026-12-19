Plan 13 local parts (steps 1, 2, 4). Nothing deployed or pushed; remote untouched; src/ and python untouched.
- Migrations: web/supabase/migrations/20261218200000_api.sql (api_tiers anon 100/free 1000/site/paid, api_keys, api_usage, api_hit, api_labels) and, separate, 20261218210000_close_anon.sql (drops anon policies, revokes search_blocks).
- Function: web/supabase/functions/api/index.ts (+ api.test.ts, config verify_jwt=false). Routes search, labels, blocks/{registry}/{name}, top, counts; 401 revoked/unknown, 429 + Retry-After. Deno tests 4/4 passed against a local stack (ports 544xx, via edge-runtime container since `functions serve` fails on a CLI env-file bug); lock-down verified locally (anon read of packages denied, API still works).
- Web: src/data/api-repository.ts + test; connectBlocks uses it only if VITE_BLOKKUR_API_URL is set (optional VITE_BLOKKUR_API_KEY), else direct reads; documented in .env.example. `pnpm check` passes.
- Ready to deploy: `supabase functions deploy api`, push 20261218200000, create a `site` key, set the two VITE vars, THEN push 20261218210000. Anton must confirm each, the CORS origin (secret API_ALLOWED_ORIGIN, default localhost:5173) and tier limits. Step 3 (key CLI) is not done, so keys must be inserted by hand until then. Local stack stopped.

## Part 2
- Step 3: src/blokkur/keys/ (contract, service, internal/api_keys_repository) + `keys` in cli.py: `create --tier free|site|paid --owner TEXT [--name]` prints id and `blk_...` key once, stores sha-256 only; `list` (no hashes); `revoke <id>`. Only --help and bad-tier parsing run; no key created, no DB call.
- Removed the `area` filter from web/supabase/functions/api/index.ts (tests never used it). Not deployed: redeploy needed.
- Live API (GET, anonymous): top packages 200, top servers 200 but empty (mcp_servers has no rows), labels 200 (477), all 3 agent-demo scenarios return 3 hits, CORS allows localhost:5173. api-repository paths match the function. Set VITE_BLOKKUR_API_URL=https://ljxhsxalooykniqnkfls.supabase.co/functions/v1/api to use it.
- `pnpm check` passes.
