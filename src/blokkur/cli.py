from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timedelta, UTC
from pathlib import Path
from typing import Any

from blokkur.core.env_file import EnvFile
from blokkur.core.progress import Progress, say_flushed
from blokkur.packages.package_contract import PackageRef
from blokkur.packages.package_service import PackageService
from blokkur.sources.ecosystems_client import EcosystemsClient


progress = say_flushed


class Cli:
    def run(self, argv: list[str] | None = None) -> int:
        argv = sys.argv[1:] if argv is None else argv
        commands = {"mcp": self.mcp, "sync": self.sync, "discover": self.discover, "label": self.label, "tree": self.tree, "serve": self.serve, "keys": self.keys, "eval": self.eval, "rescore": self.rescore, "refill": self.refill, "nightly": self.nightly}
        if argv and argv[0] in commands:
            return commands[argv[0]](argv[1:])
        return self.packages(argv)

    def packages(self, argv: list[str]) -> int:
        parser = argparse.ArgumentParser(prog="blokkur", description="Summaries for PyPI and npm packages.")
        parser.add_argument("packages", nargs="+", help="names like httpx, pypi:httpx, npm:react or npm:@scope/name")
        args = parser.parse_args(argv)
        with PackageService() as service:
            rows = service.collect(args.packages, say=progress)
        for row in rows:
            print(json.dumps(row.summary(), indent=2, default=str))
        return 0

    def mcp(self, argv: list[str]) -> int:
        from blokkur.mcp.mcp_service import MCPService

        parser = argparse.ArgumentParser(prog="blokkur mcp", description="Rank the MCP servers in the official MCP Registry.")
        parser.add_argument("--search", help="words in the name or description, e.g. postgres")
        parser.add_argument("--scan", type=int, help="inspect only this many, most downloaded first (default: all)")
        parser.add_argument("--top", type=int, default=20, help="rows in the table (--json prints all)")
        parser.add_argument("--hosted", action="store_true", help="only servers with a remote endpoint")
        parser.add_argument("--no-ci", action="store_true", help="skip CI checks (one GitHub call less per repo)")
        parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
        parser.add_argument("--fresh", action="store_true", help="ignore cached counts and registry matches")
        parser.add_argument("--workers", type=int, default=8, help="parallel requests where no batch API exists (default 8)")
        args = parser.parse_args(argv)
        with MCPService(with_ci=not args.no_ci, workers=args.workers, cache_hours=0 if args.fresh else 24) as service:
            rows = service.rank(search=args.search, limit=args.scan, hosted_only=args.hosted, say=progress)
        if args.json:
            print(json.dumps([r.summary() for r in rows], indent=2, default=str))
        else:
            self._print_servers([r.summary() for r in rows[: args.top]])
        return 0

    def discover(self, argv: list[str]) -> int:
        from blokkur.discovery.discovery_service import DiscoveryService

        parser = argparse.ArgumentParser(prog="blokkur discover", description="List the most downloaded PyPI and npm packages.")
        parser.add_argument("--pypi", type=int, default=0, help="how many PyPI projects (hugovk top-pypi-packages)")
        parser.add_argument("--npm", type=int, default=0, help="how many npm packages (ecosyste.ms, CC BY-SA 4.0)")
        parser.add_argument("--mcp", type=int, default=0, help="instead: the top N MCP Registry servers by downloads, then stars (one name a line)")
        parser.add_argument("--out", required=True, help="file to write, one registry:name a line")
        args = parser.parse_args(argv)
        if args.mcp:
            from blokkur.discovery.mcp_top_service import McpTopService

            started = time.monotonic()
            with McpTopService() as top:
                rows = top.top(args.mcp, progress)
            with open(args.out, "w") as handle:
                handle.write("\n".join(name for name, _, _ in rows) + "\n")
            for name, downloads, stars in rows[:20]:
                progress(f"{downloads:>12}  {stars:>7}  {name}")
            progress(f"wrote {len(rows)} servers to {args.out} in {time.monotonic() - started:.0f}s")
            return 0
        with DiscoveryService() as service:
            lines = service.discover(args.pypi, args.npm)
        with open(args.out, "w") as handle:
            handle.write("\n".join(lines) + "\n")
        progress(f"wrote {len(lines)} packages to {args.out}")
        return 0

    def sync(self, argv: list[str]) -> int:
        from blokkur.store.store_repository import StoreRepository

        parser = argparse.ArgumentParser(prog="blokkur sync", description="Collect packages and MCP servers and save them to Supabase.")
        parser.add_argument("packages", nargs="*", help="names like httpx or npm:react")
        parser.add_argument("--file", help="a file with one package name per line")
        parser.add_argument("--mcp-file", help="only sync the MCP servers named in this file (one a line)")
        parser.add_argument("--no-mcp", action="store_true", help="skip MCP servers")
        parser.add_argument("--batch", type=int, help="collect and save this many packages (and MCP servers) at a time")
        parser.add_argument("--skip-fresh", type=float, metavar="HOURS", help="skip packages and MCP servers saved in the last HOURS hours")
        parser.add_argument("--no-tiers", action="store_true", help="do not assign scores and tiers at the end")
        args = parser.parse_args(argv)
        names = list(args.packages) + (self._read_names(args.file) if args.file else [])
        with StoreRepository() as store:
            if args.skip_fresh is not None and names:
                names = self._skip_fresh(store, names, args.skip_fresh)
            if names:
                progress(f"saved {self._sync_packages(store, names, args.batch)} packages")
            if not args.no_mcp:
                self._sync_servers(store, args)
            if not args.no_tiers:
                store.assign_scores()
                progress("assigned scores and tiers")
        return 0

    def label(self, argv: list[str]) -> int:
        from blokkur.labels.labels_service import LabelService
        from blokkur.store.store_repository import StoreRepository

        parser = argparse.ArgumentParser(prog="blokkur label", description="Label packages and MCP servers from the designed tree with an LLM, through the Batches API (needs ANTHROPIC_API_KEY).")
        parser.add_argument("--table", choices=["packages", "mcp_servers", "all"], default="all")
        parser.add_argument("--limit", type=int, help="label at most this many items")
        parser.add_argument("--dry-run", action="store_true", help="synchronous calls, print the labels, save nothing (does not prune the tree)")
        parser.add_argument("--out", help="write the labels to this JSON lines file instead of Supabase")
        parser.add_argument("--model", help="model id (default: BLOKKUR_LABEL_MODEL or the latest Haiku)")
        parser.add_argument("--budget", type=float, help="skip labelling if the estimated cost in dollars is higher")
        parser.add_argument("--load", help="save the labels from a JSON lines file written by --out, no LLM calls")
        args = parser.parse_args(argv)
        tables = ["packages", "mcp_servers"] if args.table == "all" else [args.table]
        if args.load:
            return self._load_labels(args.load, tables)
        with LabelService(model=args.model) as service, StoreRepository() as store:
            runs = service.relabel(store, tables, limit=args.limit, sync=args.dry_run, budget=args.budget, say=progress)
            progress(f"tokens {service.tokens}, cost ${service.cost:.2f}")
            for table, run in runs.items():
                if args.dry_run:
                    for u in run.updates:
                        print(f"{u['registry']}:{u['name']}  {' '.join(u['primary_labels'])} | {' '.join(set(u['labels']) - set(u['primary_labels']))}  {u['kind']}")
                elif args.out:
                    with open(args.out, "a") as handle:
                        handle.writelines(json.dumps(u) + "\n" for u in run.updates)
                    progress(f"{table}: wrote {len(run.updates)} labelled rows to {args.out}")
                else:
                    progress(f"{table}: saved labels for {store.save_labels(table, run.updates)}")
                for key, reason in list(run.failed.items())[:10]:
                    progress(f"{table}: no labels for {key}: {reason}")
            if not args.dry_run:
                service.taxonomy.save()
                progress(f"tree has {len(service.taxonomy.labels)} sublabels in {len(service.taxonomy.areas)} areas")
        return 0

    def nightly(self, argv: list[str]) -> int:
        import tempfile

        from blokkur.labels.labels_service import LabelService
        from blokkur.nightly.nightly_contract import BATCH, BUDGET, SKIP_FRESH_HOURS, Phase
        from blokkur.nightly.nightly_service import NightlyService
        from blokkur.store.store_repository import StoreRepository

        parser = argparse.ArgumentParser(prog="blokkur nightly", description="Refresh every package and MCP server, rescore, assign tiers and relabel changed rows.")
        parser.add_argument("--packages-file", default="packages-top.txt")
        parser.add_argument("--mcp-file", default="mcp-top.txt")
        parser.add_argument("--limit", type=int, help="only the first N packages and N // 3 MCP servers")
        parser.add_argument("--budget", type=float, default=BUDGET, help="skip labelling if the estimate in dollars is higher")
        args = parser.parse_args(argv)
        packages = self._read_names(args.packages_file)
        servers = self._read_names(args.mcp_file)
        if args.limit:
            packages, servers = packages[: args.limit], servers[: max(1, args.limit // 3)]
        scratch = tempfile.TemporaryDirectory()
        server_file = Path(scratch.name) / "mcp.txt"
        server_file.write_text("\n".join(servers) + "\n")
        store = StoreRepository()

        def sync_packages() -> dict[str, float]:
            fresh = self._skip_fresh(store, packages, SKIP_FRESH_HOURS)
            return {"packages": self._sync_packages(store, fresh, BATCH) if fresh else 0}

        def sync_servers() -> dict[str, float]:
            options = argparse.Namespace(mcp_file=str(server_file), skip_fresh=SKIP_FRESH_HOURS, batch=BATCH)
            return {"servers": self._sync_servers(store, options)}

        def rescore() -> dict[str, float]:
            return {"rescored": self.rescore(["--all"]) == 0}

        def label() -> dict[str, float]:
            with LabelService() as service:
                runs = service.relabel(store, ["packages", "mcp_servers"], budget=args.budget, say=progress)
                saved = sum(store.save_labels(table, run.updates) for table, run in runs.items() if run.updates)
                for table, run in runs.items():
                    for key, reason in list(run.failed.items())[:10]:
                        progress(f"{table}: no labels for {key}: {reason}")
                if saved:
                    service.taxonomy.save()
                progress(f"tokens {service.tokens}, cost ${service.cost:.2f}")
                return {"relabelled": saved, "cost": service.cost}

        phases = [Phase("sync packages", sync_packages), Phase("sync MCP servers", sync_servers), Phase("rescore and tiers", rescore), Phase("label", label)]
        try:
            report = NightlyService(phases).run()
        finally:
            store.close()
            scratch.cleanup()
        if report is None:
            return 1
        print(report.line())
        return 1 if report.failed else 0

    def _load_labels(self, path: str, tables: list[str]) -> int:
        from blokkur.store.store_repository import StoreRepository

        with open(path) as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
        with StoreRepository() as store:
            for table in tables:
                picked = [r for r in rows if (r["registry"] == "mcp") == (table == "mcp_servers")]
                progress(f"{table}: saved labels for {store.save_labels(table, picked)} of {len(picked)}")
        return 0

    def refill(self, argv: list[str]) -> int:
        from blokkur.sources.mcp_registry_client import MCPRegistryClient
        from blokkur.store.store_repository import StoreRepository

        parser = argparse.ArgumentParser(prog="blokkur refill", description="Refill env_vars and hosting of the stored MCP servers from the official MCP Registry alone.")
        parser.add_argument("--mcp", action="store_true", required=True, help="refill the MCP servers")
        parser.parse_args(argv)
        with MCPRegistryClient() as registry, StoreRepository() as store:
            stored = {r["name"] for r in store.rows("mcp_servers", "name")}
            updates = [
                {
                    "name": s.name,
                    "registry": "mcp",
                    "hosted": s.hosted,
                    "hosting": "remote" if s.hosted else "local",
                    "env_vars": s.env_vars or None,
                }
                for s in registry.servers()
                if s.name in stored
            ]
            progress(f"saved {store.save_scores('mcp_servers', updates)} MCP servers")
        return 0

    def rescore(self, argv: list[str]) -> int:
        from blokkur.mcp.mcp_contract import MCPServerInsight
        from blokkur.packages.internal.rank_score import RankScore
        from blokkur.store.store_repository import StoreRepository

        parser = argparse.ArgumentParser(prog="blokkur rescore", description="Recompute scores from stored rows, with no API calls.")
        parser.add_argument("--mcp", action="store_true", help="rescore the MCP servers")
        parser.add_argument("--packages", action="store_true", help="rescore the packages")
        parser.add_argument("--all", action="store_true", help="rescore packages and MCP servers")
        args = parser.parse_args(argv)
        if not (args.mcp or args.packages or args.all):
            parser.error("choose --mcp, --packages or --all")
        package_columns = ",".join(sorted({"registry", "name", "deprecated", "repo", "dependents", "dependent_repos", *MCPServerInsight.STORED} - {"repo_check"}))
        server_columns = ",".join(sorted(MCPServerInsight.STORED))
        with StoreRepository() as store:
            if args.packages or args.all:
                stored = store.rows("packages", package_columns)
                meter = Progress("rescore packages", len(stored))
                updates = []
                for row in stored:
                    updates.append({"registry": row["registry"], "name": row["name"], **RankScore(row).fields()})
                    meter.tick()
                meter.finish()
                progress(f"saved {store.save_scores('packages', updates, 'registry,name')} package scores")
            if args.mcp or args.all:
                stored = store.rows("mcp_servers", server_columns)
                meter = Progress("rescore MCP servers", len(stored))
                updates = []
                for row in stored:
                    updates.append({"name": row["name"], "registry": row["registry"], **MCPServerInsight.score(row, row["repo_check"])})
                    meter.tick()
                meter.finish()
                progress(f"saved {store.save_scores('mcp_servers', updates)} MCP server scores")
            store.assign_scores()
            progress("assigned scores and tiers")
        return 0

    def eval(self, argv: list[str]) -> int:
        from collections import Counter

        from blokkur.evals.evals_service import MODELS, EvalService, GoldValidator
        from blokkur.evals.internal.agent import SearchAgent
        from blokkur.evals.internal.local_search import LocalSearch
        from blokkur.labels.labels_contract import Taxonomy
        from blokkur.search.search_contract import overview
        from blokkur.search.search_repository import SearchRepository
        from blokkur.search.search_service import SearchService
        from blokkur.sources.anthropic_client import AnthropicClient
        from blokkur.store.store_repository import StoreRepository

        parser = argparse.ArgumentParser(prog="blokkur eval", description="Let a model use labels() and search() on the gold questions and print the recall of the expected packages.")
        parser.add_argument("--file", default="evals/search.json", help="gold set")
        parser.add_argument("--models", default=",".join(MODELS), help="comma-separated stand-in agents")
        parser.add_argument("--labels", help="search a labels file (blokkur label --out) instead of Supabase")
        parser.add_argument("--validate", metavar="OUT", help="rewrite the gold set: Opus writes each plain question and answers it alone; keep expected packages both agree on")
        args = parser.parse_args(argv)
        with StoreRepository() as store:
            if args.validate:
                with AnthropicClient() as client:
                    known = {f"{r['registry']}:{r['name']}" for r in store.rows("packages", "registry,name")}
                    result = GoldValidator(client)
                    outcome = result.validate(json.loads(Path(args.file).read_text()), known)
                    Path(args.validate).write_text(json.dumps(outcome.kept, indent=2, ensure_ascii=False) + "\n")
                    progress(f"kept {len(outcome.kept)} questions ({outcome.changed} with fewer expected packages), dropped {len(outcome.dropped)}: {'; '.join(outcome.dropped)}; judge cost ${result.cost:.2f}")
                return 0
            taxonomy = Taxonomy.load()
            counts = Counter(label for table in ("packages", "mcp_servers") for row in store.rows(table, "labels") for label in row["labels"] or [])
            listing = overview(taxonomy.labels, counts)
            repository = LocalSearch(Path(args.labels), store) if args.labels else SearchRepository()
            service = SearchService(repository, taxonomy)
            runs = []
            with AnthropicClient() as client:
                for model in args.models.split(","):
                    runner = EvalService(SearchAgent(client, model, service, listing), Path(args.file))
                    results = runner.run()
                    runs.append((model, runner.overall(results), sum(r.rate == 1 for r in results), results))
        print(f"{'model':20} {'recall':>8} {'fully found':>12}")
        for model, rate, full, results in runs:
            print(f"{model:20} {rate:8.2%} {f'{full}/{len(results)}':>12}")
        model, rate, _, results = max(runs, key=lambda run: run[1])
        print(f"\n10 worst questions of the best run ({model}, {rate:.2%}):")
        for r in sorted(results, key=lambda r: r.rate)[:10]:
            print(f"{r.rate:7.2%}  {r.query.question[:70]:70} {len(r.found)}/{len(r.query.expected)}  labels: {' '.join(r.picked) or '-'}  missing: {' '.join(r.missing) or '-'}")
        return 0

    def tree(self, argv: list[str]) -> int:
        from blokkur.labels.labels_tree_service import TreeService
        from blokkur.store.store_repository import StoreRepository

        parser = argparse.ArgumentParser(prog="blokkur tree", description="Design the label tree with Opus from every stored package.")
        parser.add_argument("--budget", type=float, default=15.0, help="stop if the estimated cost in dollars is higher")
        parser.add_argument("--estimate", action="store_true", help="print the estimate and stop")
        args = parser.parse_args(argv)
        with TreeService() as service:
            with StoreRepository() as store:
                chunks = service.chunks(service.lines(store))
            estimate = service.estimate(chunks)
            progress(f"{sum(map(len, chunks))} packages in {len(chunks)} chunks, estimated cost ${estimate:.2f}, budget ${args.budget:.2f}")
            if args.estimate or estimate > args.budget:
                return 0 if args.estimate else 1
            tree = service.design(chunks, say=progress)
            progress(f"{len(tree['areas'])} areas, {sum(len(a['sublabels']) for a in tree['areas'])} sublabels -> {service.path}")
            progress(f"tokens {service.tokens}, cost ${service.cost:.2f}")
        return 0

    def serve(self, argv: list[str]) -> int:
        from blokkur.search.search_mcp_server import SearchMCPServer

        argparse.ArgumentParser(prog="blokkur serve", description="Run the blokkur MCP server on stdio for agents.").parse_args(argv)
        SearchMCPServer().run()
        return 0

    def keys(self, argv: list[str]) -> int:
        from blokkur.keys.keys_contract import TIERS
        from blokkur.keys.keys_service import KeysService

        parser = argparse.ArgumentParser(prog="blokkur keys", description="Manage API keys. Only the sha-256 hash is stored.")
        sub = parser.add_subparsers(dest="action", required=True)
        create = sub.add_parser("create", help="make a key and print it once")
        create.add_argument("--tier", required=True, choices=TIERS)
        create.add_argument("--owner", required=True, help="who the key is for")
        create.add_argument("--name", help="label for the key (default: the owner)")
        sub.add_parser("list", help="list keys without hashes")
        revoke = sub.add_parser("revoke", help="revoke a key by id")
        revoke.add_argument("id")
        args = parser.parse_args(argv)
        with KeysService() as service:
            if args.action == "create":
                made = service.create(args.tier, args.owner, args.name)
                print(f"id:   {made.id}\ntier: {made.tier}\nkey:  {made.key}")
                progress("this key is shown once; only its hash is stored")
            elif args.action == "list":
                for row in service.listing():
                    state = f"revoked {row['revoked_at']}" if row["revoked_at"] else "active"
                    print(f"{row['id']}  {row['tier']:<5}  {row['owner_email']}  {row['name']}  {row['created_at']}  {state}")
            elif not service.revoke(args.id):
                progress(f"no active key {args.id}")
                return 1
            else:
                progress(f"revoked {args.id}")
        return 0

    @staticmethod
    def _sync_packages(store: Any, names: list[str], batch: int | None) -> int:
        size = batch or len(names)
        meter = Progress("sync packages", len(names))
        saved = 0
        with PackageService() as service:
            for start in range(0, len(names), size):
                chunk = names[start:start + size]
                rows = service.collect(chunk, say=progress)
                saved += store.save_packages(r.summary() for r in rows)
                meter.tick(len(chunk))
                meter.report()
        return saved

    @staticmethod
    def _sync_servers(store: Any, args: argparse.Namespace) -> int:
        from blokkur.mcp.mcp_service import MCPService

        with MCPService() as service:
            rows = service.listed(say=progress)
            if args.mcp_file:
                wanted = set(Cli._read_names(args.mcp_file))
                rows = [r for r in rows if r.name in wanted]
                progress(f"{len(rows)} MCP servers from {args.mcp_file}")
            if args.skip_fresh is not None:
                cutoff = datetime.now(UTC) - timedelta(hours=args.skip_fresh)
                fresh = {r["name"] for r in store.rows("mcp_servers", "registry,name,updated_at") if datetime.fromisoformat(r["updated_at"]) >= cutoff}
                rows = [r for r in rows if r.name not in fresh]
                progress(f"skipping {len(fresh)} MCP servers saved in the last {args.skip_fresh:g} hours")
            size = args.batch or len(rows) or 1
            meter = Progress("sync MCP servers", len(rows))
            saved = 0
            for start in range(0, len(rows), size):
                done = service.inspect(rows[start:start + size], say=progress)
                saved += store.save_mcp_servers(r.summary() for r in done)
                meter.tick(len(done))
                meter.report()
        progress(f"saved {saved} MCP servers")
        return saved

    @staticmethod
    def _skip_fresh(store: Any, names: list[str], hours: float) -> list[str]:
        cutoff = datetime.now(UTC) - timedelta(hours=hours)
        fresh = {
            (row["registry"], row["name"])
            for row in store.rows("packages", "registry,name,updated_at")
            if datetime.fromisoformat(row["updated_at"]) >= cutoff
        }
        kept = []
        for name in names:
            ref = PackageRef.parse(name)
            if EcosystemsClient.key(ref.system, ref.name) not in fresh:
                kept.append(name)
        progress(f"skipping {len(names) - len(kept)} packages saved in the last {hours:g} hours")
        return kept

    @staticmethod
    def _read_names(path: str) -> list[str]:
        with open(path) as handle:
            return [line.strip() for line in handle if line.strip() and not line.startswith("#")]

    @staticmethod
    def _print_servers(rows: list[dict[str, Any]]) -> None:
        def cell(value: Any, width: int) -> str:
            return f"{value:>{width}}" if value is not None else f"{'—':>{width}}"

        print(f"{'score':>5}  {'stars':>7}  {'dl/mo':>9}  {'deps':>7}  {'vulns':>5}  {'card':>4}  {'repo':<8}  name")
        for s in rows:
            card = f"{s['scorecard']:.1f}" if s["scorecard"] is not None else None
            print(
                f"{cell(s['raw_score'], 5)}  {cell(s['stars'], 7)}  {cell(s['downloads_last_month'], 9)}  "
                f"{cell(s['dependents'], 7)}  {cell(s['known_vulnerabilities'], 5)}  "
                f"{cell(card, 4)}  {s['repo_check']:<8}  {s['name']}"
            )


def main(argv: list[str] | None = None) -> int:
    EnvFile().load()
    return Cli().run(argv)
