# Plan 02: fill the Scorecard gaps

## Finding

11 of 40 packages show "no data from scorecard: not scanned by OpenSSF Scorecard":
react (react/react), vitest, openai-node, fastapi, hono, anthropic-sdk-typescript, typer,
modelcontextprotocol/typescript-sdk, prisma (prisma/prisma-cli), drizzle-orm, anthropic-sdk-python.

These are popular repos, so a missing scan is unlikely. Most were renamed or transferred
(tiangolo/fastapi → fastapi/fastapi, tiangolo/typer → fastapi/typer, yusukebe/hono → honojs/hono,
facebook/react → react/react). We ask deps.dev for the name GitHub returns now; the weekly
OpenSSF scan is stored under the old name. prisma/prisma-cli also looks like the wrong repo
(the package lives in prisma/prisma).

Missing Scorecard counts as 0 in the security, maintenance and quality scores, so these
packages are ranked too low.

## Step 1: confirm (run by hand, 2 minutes)

```
curl -s https://api.deps.dev/v3/projects/github.com%2Ffastapi%2Ffastapi | head -c 300
curl -s https://api.deps.dev/v3/projects/github.com%2Ftiangolo%2Ffastapi | head -c 300
curl -s https://api.securityscorecards.dev/projects/github.com/fastapi/fastapi | head -c 300
curl -s https://registry.npmjs.org/prisma/latest | python3 -c "import json,sys; print(json.load(sys.stdin).get('repository'))"
```

If the old name has a scorecard and the new one doesn't, the cause is confirmed.

## Step 2: look up every known name

- `sources/github_client.py`: the GraphQL query already resolves redirects. Keep both names:
  the declared one (from the package metadata) and `nameWithOwner`.
- `packages/internal/repo_signals.py`: ask deps.dev's project batch for all names of a repo
  (declared, canonical). Use the first scorecard found, newest `date` wins.
- Then try `https://api.securityscorecards.dev/projects/github.com/{owner}/{repo}` for repos
  still without one (new client `sources/scorecard_client.py`, 1 request a repo, cache 7 days).

## Step 3: fix wrong repos

- `core/repo_url.py`: an npm `repository.directory` (monorepo) must not change the repo.
  Check why prisma resolves to prisma/prisma-cli: likely `homepage` or `bugs` wins over
  `repository`. Order: `repository.url`, then deps.dev SOURCE_REPO link, then `bugs`, then `homepage`.

## Step 4: still missing

- Keep "not scanned" as an unavailable note, not red: it's a gap in the source, not a
  problem with the package. Show it as a muted line.
- Score: a missing Scorecard is left out of the mean (like coverage) instead of counting 0,
  only when the repo exists. No repo still counts 0.

## Checks

- Fake API harness (`checks/refactor`): add a renamed repo case (declared old name has a
  scorecard, new name doesn't) and a monorepo `repository.directory` case.
- Real run: `python -m blokkur packages npm:react pypi:fastapi npm:prisma npm:hono` shows a
  Scorecard for all four.
