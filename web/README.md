# blokkur web

The blokkur directory: packages and MCP servers ranked by real-world signals. Every value is in the row; there are no detail pages.
Built on our own `src/ui` layer (React, Vite, CSS Modules, tokens) and Supabase. Styled by [DESIGN.md](../DESIGN.md)
through tokens (`src/ui/tokens.css`).

```bash
pnpm install
cp .env.example .env      # keys from `supabase status`
pnpm db:start             # Docker + Supabase CLI; applies supabase/migrations and seed.sql
pnpm dev                  # http://localhost:5173
pnpm check                # typecheck, lint, format, tests, build
```

Data: `python -m blokkur sync` (from the repo root) collects the top 10k npm and 10k PyPI packages and the top 5k MCP servers
from the official MCP Registry, and upserts them into `packages` and `mcp_servers`. The nightly run will be on Anton's laptop
(planned); Logs go to `../log/`.

Authorization: the directory is public and read-only. RLS allows `select` to everyone and nothing else; only the
sync writes, server-side, with the service-role key. The browser gets the publishable key only.

Routes: `#/` landing (with pricing), `#/packages`, `#/mcp`, `#/how` (how it works), `#/sources`, `#/terms`.
