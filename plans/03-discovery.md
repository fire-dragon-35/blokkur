# Plan 03: discover the top packages and run a resumable full sync

Goal: sync the top 10k PyPI and top 10k npm packages in one overnight run that can stop and resume.

## 1. Discovery command

`python -m blokkur discover --pypi 10000 --npm 10000 --out packages.txt`
writes one `registry:name` a line, most used first.

- PyPI: hugovk's top PyPI list (30 days of downloads, ~15k projects, updated monthly).
  `https://hugovk.github.io/top-pypi-packages/top-pypi-packages.min.json`
  (check the URL first; older name: `top-pypi-packages-30-days.min.json`). Keep `rows[].project`.
- npm: ecosyste.ms packages API, sorted by downloads:
  `https://packages.ecosyste.ms/api/v1/registries/npmjs.org/packages?sort=downloads&order=desc&per_page=100&page=N`
  Check the real sort field names in their API docs first (it may be `downloads` or `dependent_packages_count`).
  Stop at the requested count. Credit ecosyste.ms (CC BY-SA 4.0) as now.
- New code: `sources/top_pypi_client.py`; add a `top_packages(registry, n)` method to `sources/ecosystems_client.py`;
  `discovery/discovery_service.py` (class `DiscoveryService`); `Cli.discover` in `cli.py`.
  Follow the existing feature layout (contract, service, internal/).

## 2. Resumable sync

`python -m blokkur sync --file packages.txt --no-mcp --batch 500 --skip-fresh 24`

- `--batch N`: collect and save N packages at a time, so a crash loses at most one batch.
- `--skip-fresh H`: read `registry,name,updated_at` from Supabase first and skip rows updated in the last H hours.
  Rerunning the same command resumes.
- Print progress per batch: `batch 7/40: 500 packages saved, 3h12m elapsed`.
- Keep existing caches and rate-limit waits as they are.

## 3. Size and time check before the big run

1. Run discovery, then sync only the first 1000 (`head -1000 packages.txt > first.txt`).
2. In the Supabase SQL editor: `select pg_size_pretty(pg_total_relation_size('packages'));`
3. Report: time for 1000, table size, and the projected size and time for 20k.
   Free plan limit is 500 MB; stop and report if the projection is over 400 MB.

## 4. MCP servers without Glama

`sync` with MCP enabled but no `GLAMA_API_KEY`: list servers from the official MCP Registry only
(packages, repo, downloads, all signals; no tools or tool quality). Today it needs Glama; make Glama optional:
when the key is missing, skip Glama and say so once.

## Rules

No comments, no new Python tests, minimal object-oriented code, no git write commands.
Run `cd web && npx -y pnpm@latest check` if web files change. Report in 5 lines or fewer.
