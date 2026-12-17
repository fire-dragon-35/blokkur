import argparse
import json
import sys

from blokkur.insights import Collector


def progress(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def packages_main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="blokkur", description="Summaries for PyPI and npm packages.")
    parser.add_argument(
        "packages", nargs="+", help="names like httpx, pypi:httpx, npm:react or npm:@scope/name"
    )
    args = parser.parse_args(argv)
    with Collector() as collector:
        rows = collector.collect_many(args.packages, say=progress)
    for row in rows:
        print(json.dumps(row.summary(), indent=2, default=str))
    return 0


def mcp_main(argv: list[str]) -> int:
    from blokkur.mcp_ranking import MCPRanker

    parser = argparse.ArgumentParser(
        prog="blokkur mcp", description="Rank the MCP servers Glama lists (at most 1000)."
    )
    parser.add_argument("--search", help="Glama search, e.g. postgres")
    parser.add_argument(
        "--scan", type=int, default=None,
        help="inspect only this many, most downloaded first (default: all)",
    )
    parser.add_argument("--top", type=int, default=20, help="rows in the table (--json prints all)")
    parser.add_argument("--hosted", action="store_true", help="only servers with a remote endpoint")
    parser.add_argument("--no-ci", action="store_true", help="skip CI checks (one GitHub call less per repo)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    parser.add_argument("--fresh", action="store_true", help="ignore cached counts and registry matches")
    parser.add_argument("--workers", type=int, default=8, help="parallel requests where no batch API exists (default 8)")
    args = parser.parse_args(argv)

    with MCPRanker(
        with_ci=not args.no_ci, workers=args.workers, cache_hours=0 if args.fresh else 24
    ) as ranker:
        rows = ranker.rank(
            search=args.search, limit=args.scan, hosted_only=args.hosted, progress=progress
        )

    if args.json:
        print(json.dumps([r.summary() for r in rows], indent=2, default=str))
        return 0
    rows = rows[: args.top]
    print(f"{'score':>5}  {'tools':>5}  {'stars':>7}  {'dl/mo':>9}  {'deps':>7}  {'vulns':>5}  {'card':>4}  {'repo':<8}  name")
    for r in rows:
        s = r.summary()
        fmt = lambda v, w: f"{v:>{w}}" if v is not None else f"{'—':>{w}}"
        card = f"{s['scorecard']:.1f}" if s["scorecard"] is not None else None
        print(f"{s['rank_score']:>5}  {fmt(s['tool_count'], 5)}  {fmt(s['stars'], 7)}  {fmt(s['downloads_last_month'], 9)}  "
              f"{fmt(s['dependents'], 7)}  {fmt(s['known_vulnerabilities'], 5)}  "
              f"{fmt(card, 4)}  {s['repo_check']:<8}  {s['name']}  {s['glama_url']}")
    if rows:
        print("\ntools and tool quality: Glama, https://glama.ai")
    return 0


def sync_main(argv: list[str]) -> int:
    from blokkur.mcp_ranking import MCPRanker
    from blokkur.store import SupabaseStore

    parser = argparse.ArgumentParser(
        prog="blokkur sync", description="Collect packages and MCP servers and save them to Supabase."
    )
    parser.add_argument("packages", nargs="*", help="names like httpx or npm:react")
    parser.add_argument("--file", help="a file with one package name per line")
    parser.add_argument("--no-mcp", action="store_true", help="skip MCP servers")
    args = parser.parse_args(argv)

    names = list(args.packages)
    if args.file:
        with open(args.file) as handle:
            names += [line.strip() for line in handle if line.strip() and not line.startswith("#")]
    with SupabaseStore() as store:
        if names:
            with Collector() as collector:
                rows = collector.collect_many(names, say=progress)
            progress(f"saved {store.save_packages(r.summary() for r in rows)} packages")
        if not args.no_mcp:
            with MCPRanker() as ranker:
                servers = ranker.rank(progress=progress)
            progress(f"saved {store.save_mcp_servers(r.summary() for r in servers)} MCP servers")
    return 0


def label_main(argv: list[str]) -> int:
    import json

    from blokkur.labels import Item, Labeller, evaluate

    parser = argparse.ArgumentParser(
        prog="blokkur label", description="Label packages and MCP servers with an LLM (needs ANTHROPIC_API_KEY)."
    )
    parser.add_argument("--eval", metavar="FILE", help="label a test set and score it against its expected labels")
    parser.add_argument("--table", choices=["packages", "mcp_servers", "all"], default="all")
    parser.add_argument("--limit", type=int, help="label at most this many items")
    parser.add_argument("--dry-run", action="store_true", help="print the labels instead of saving them")
    parser.add_argument("--model", help="model id (default: BLOKKUR_LABEL_MODEL or the latest Haiku)")
    args = parser.parse_args(argv)

    with Labeller(model=args.model) as labeller:
        if args.eval:
            with open(args.eval) as handle:
                cases = json.load(handle)
            print(f"model: {labeller.model}, label set v{labeller.taxonomy.version}")
            print(evaluate(labeller, cases, progress).report())
            return 0

        from blokkur.store import SupabaseStore

        tables = ["packages", "mcp_servers"] if args.table == "all" else [args.table]
        with SupabaseStore() as store:
            for table in tables:
                columns = "registry,name,description,labels_hash" + (",title,tools" if table == "mcp_servers" else "")
                rows = store.rows(table, columns)
                todo = [
                    (row, item)
                    for row in rows
                    if (item := Item.from_row(row)) and row.get("labels_hash") != item.fingerprint(labeller.taxonomy)
                ][: args.limit]
                progress(f"{table}: {len(todo)} of {len(rows)} need labels")
                found, failed = labeller.label([item for _, item in todo], progress)
                updates = []
                for row, item in todo:
                    result = found.get(item.key)
                    if result is None:
                        continue
                    updates.append(
                        {
                            "registry": row["registry"],
                            "name": row["name"],
                            "labels": result.labels,
                            "integrates_with": result.integrates_with,
                            "kind": result.kind,
                            "labels_hash": item.fingerprint(labeller.taxonomy),
                        }
                    )
                if args.dry_run:
                    for u in updates:
                        print(f"{u['registry']}:{u['name']}  {' '.join(u['labels'])}  [{', '.join(u['integrates_with'])}]  {u['kind']}")
                else:
                    progress(f"{table}: saved labels for {store.save_labels(table, updates)}")
                for key, reason in list(failed.items())[:10]:
                    progress(f"{table}: no labels for {key}: {reason}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "mcp":
        return mcp_main(argv[1:])
    if argv and argv[0] == "sync":
        return sync_main(argv[1:])
    if argv and argv[0] == "label":
        return label_main(argv[1:])
    return packages_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
