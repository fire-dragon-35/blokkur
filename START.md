# Start here (for a new planner chat)

Read this, then `CLAUDE.md` (project, rules), then `plans/handover.md` (current state), then the newest files in `plans/`.
Repo on Anton's laptop: `~/repositories/blokkur` (reach it through the laptop link).

## Roles

- **Planner (you, Opus, in the Claude app on desktop or phone):** write plans as `plans/NN-name.md`, review reports, answer Anton. Don't write code yourself unless it's a one-line fix.
- **Worker (Sonnet, in Claude Code on the laptop):** defined in `.claude/agents/worker.md`. Anton starts it with "do plans/NN with the worker". It writes its report to `plans/NN-report.md`. Read that file yourself; don't ask Anton to paste it.
- A plan must stand alone: goal, files, exact steps, checks, "done when". The worker has no memory of this chat.

## API keys

- In `~/.config/blokkur/.env` (chmod 600); the CLI loads it at start. GitHub Actions has the same keys as repo secrets.
- Set: GitHub, Anthropic, Supabase (URL, secret key, publishable key). Not set: Codecov, GitLab (both optional).
- Never read, print or copy the values. The web app's publishable key is in `web/.env.local` (git-ignored).

## Web app for debugging

- Keep the dev server running in its own terminal: `cd ~/repositories/blokkur/web && npx -y pnpm@latest dev`.
- It serves http://localhost:5173 and reloads on every save. Look at it with Claude in Chrome on the laptop.
- If the page is blank or stuck on "Loading…", check the terminal running the dev server first, then the browser console.

## Checks

- Web: `cd web && npx -y pnpm@latest check` (lint, types, tests, build).
- Python: `source .venv/bin/activate && python -m blokkur packages pypi:httpx npm:react` for a quick real run.
- Database changes: a new file in `web/supabase/migrations/`, dry-run, then `supabase db push --remote=ljxhsxalooykniqnkfls --yes` after Anton's explicit yes. Workers never push or deploy.
- Long runs: write logs to `log/` (git-ignored), e.g. `log/sync.log`.
