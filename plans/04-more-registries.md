# 04: registries beyond PyPI and npm (rewritten 19 Dec 2026)

Goal: blokkur covers the main languages, not just Python and JavaScript.
Add six registries in this order. Each gets a registry key, used as in `cargo:serde` or `maven:com.google.guava:guava`.

| registry | language | key |
|---|---|---|
| crates.io | Rust | `cargo` |
| Go modules | Go | `go` |
| Maven | Java, Kotlin | `maven` |
| NuGet | .NET | `nuget` |
| RubyGems | Ruby | `rubygems` |
| Packagist | PHP | `packagist` |

Read CLAUDE.md and `plans/handover.md` first. This plan builds on the current code: `sources/`, `discovery/`, `packages/`, `labels/` and `store/`, percentile tiers (plan 29), neutral shrinkage (plan 28) and the nightly job (plan 30).

## 1. Research (no code), then stop and report

For each registry, write in the report:
- **top-N list:** ecosyste.ms `registries/<name>/packages`, sorted by downloads, or by `dependent_packages_count` where downloads don't exist (Go, Maven). Check the real registry names and sort fields.
- **metadata and repo URL:** the registry's own API, or ecosyste.ms if that is enough.
- **downloads:** what exists and over which window (total or recent). Never invent a number: if there is none, leave it null.
- **deps.dev:** which systems it accepts for versions, advisories and Scorecard (it covers Cargo, Go, Maven and NuGet; check RubyGems and Packagist). **osv.dev:** the ecosystem name.
- **limits:** the rate limits and terms of every API used. Stop if a registry needs paid access or scraping, or if its terms forbid a competing product (as Glama's did).
- **estimate:** the time for a full nightly refresh of 10k rows, from the rate limits.

**Stop after step 1** and write the research part of `plans/04-report.md`. The planner decides which registries go ahead.

## 2. Clients and discovery

- Add one client per API in `sources/`, e.g. `crates_client.py`, and reuse `ecosystems_client.py` where it already gives the data.
- `discover` takes one flag per registry (`--cargo 2000 --go 2000 ...`); extend `discovery/discovery_service.py`.
- `PackageService` dispatches by registry. The PyPI and npm paths stay unchanged.

## 3. Score and tiers

- **Adoption:** use downloads where they exist. Where they are null, use dependents from ecosyste.ms only. Scale within each registry; never compare raw downloads across registries.
- **Missing inputs** (for example Go has no downloads): they shrink to neutral exactly as plan 28 does. Add no special case.
- **Tiers:** each registry is its own list in `assign_tiers()`, which is already partitioned by registry. Check that, and change it only if needed.
- Update `packages/internal/rank_score.py` and README.md's formula together.

## 4. Labels

- New rows are labelled by the existing `label` command, with the tree in `labels/tree.json`.
- If a common area is missing for these languages (for example Rust async runtimes or Java DI), propose new sublabels in the report. Do not change the tree yourself.
- After labelling, run `python -m blokkur eval` to make sure PyPI and npm recall doesn't drop.

## 5. Database, nightly and web

- Check that `registry` constraints, `search_blocks`, `compare_blocks` and the API accept the new values. If they don't, write a migration in `web/supabase/migrations/` that builds on the latest function bodies. Don't push it.
- **Size:** packages take about 1.75 kB a row (35 MB for 20k). The database is 61 MB of the 500 MB free plan. Report the projected size at 10k rows per registry.
- **Nightly:** `nightly` reads the new registries' lists, and its log shows each registry as its own phase.
- **Web:** show the registry name and a filter for the new registries. A null download count shows as missing, per DESIGN.md §7. Run `cd web && npx -y pnpm@latest check`.

## 6. Trial

Discover 200 per approved registry, sync and label them, then report for each registry:
- rows saved
- the share without downloads, without Scorecard and without severity
- the score spread and the tier counts
- the label coverage
- the eval before and after

## Done when

Step 1 is reported and approved. After that, `discover`, `sync`, `label` and `nightly` work for every approved registry on the 200 trial, the web check passes, and `plans/04-report.md` is written.

## Rules

- No comments, no new Python tests, minimal object-oriented code.
- No git write commands, no `db push`, no deploy, no keys printed.
