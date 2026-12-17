# blokkur web

The blokkur directory: packages and MCP servers ranked by real-world signals, with a page per item.
Built on [frame](../../frame) (React, Vite, CSS Modules, tokens) and Supabase. Styled by [DESIGN.md](../DESIGN.md)
through a frame theme (`src/theme.ts`) and tokens (`src/tokens.css`).

```bash
pnpm install              # frame is installed from ../../frame (rerun after changing frame)
cp .env.example .env      # keys from `supabase status`
pnpm db:start             # Docker + Supabase CLI; applies supabase/migrations and seed.sql
pnpm dev                  # http://localhost:5173
pnpm check                # typecheck, lint, format, tests, build
```

Data: `python -m blokkur sync --file packages.txt` (from the repo root) collects packages and every MCP server Glama
lists and upserts them into `packages` and `mcp_servers`. It runs nightly in `.github/workflows/sync.yml` with the
secrets `BLOKKUR_GITHUB_TOKEN`, `GLAMA_API_KEY`, `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`.

Authorization: the directory is public and read-only. RLS allows `select` to everyone and nothing else; only the
sync writes, server-side, with the service-role key. The browser gets the publishable key only.

Routes: `#/` packages, `#/mcp` MCP servers, `#/packages/<registry>/<name>`, `#/mcp/<name>`.

Glama's data is under its API Data License: every page that shows it credits Glama with a link, and each server
links to its Glama listing.
