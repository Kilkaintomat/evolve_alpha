"""Run known research backends in isolated processes and preserve provenance."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def resolve(path):
    p = Path(path).expanduser()
    return p.resolve() if p.is_absolute() else (ROOT / p).resolve()


def verify_sources():
    manifest = read_json(ROOT / "config/source-manifest.json")
    for item in manifest["files"]:
        if sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError("Pinned reference changed: " + item["path"])
    return manifest


def run(args):
    registry = read_json(ROOT / "config/strategies.json")
    strategy = registry[args.strategy]
    verify_sources()
    config = read_json(resolve(args.config or strategy["config"]))
    if args.data_root:
        config["data_root"] = str(resolve(args.data_root))
    if args.context:
        config["context"] = str(resolve(args.context))
    if args.trials is not None:
        config["trials"] = args.trials
    if type(config.get("trials")) is not int or not 1 <= config["trials"] <= 240:
        raise ValueError("trials must be in 1..240")
    if config.get("candidate") and (strategy["backend"] != "paris-alpha" or strategy["strategy_type"] != "wf_calmar_ruonia"):
        raise ValueError("Entry-filter candidates require the wf_calmar_ruonia evaluator")
    if config.get("candidate") and not config.get("variant_id"):
        raise ValueError("Candidate config must declare variant_id")
    if "entry_sigma" in config:
        if strategy["backend"] != "pairs-minute" or config["trials"] != 1:
            raise ValueError("entry_sigma requires the minute-pair baseline with one trial per window")
        if type(config["entry_sigma"]) not in (int, float) or config["entry_sigma"] not in [n / 10 for n in range(8, 18)]:
            raise ValueError("entry_sigma must be 0.8..1.7 in steps of 0.1, above the 0.7 exit")
    now = datetime.now(timezone.utc)
    output = resolve(args.output or f"artifacts/{args.strategy}/{now:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}")
    output.mkdir(parents=True, exist_ok=False)
    spec = {"strategy_id": args.strategy, **strategy, "config": config}
    write_json(output / "request.json", spec)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONDONTWRITEBYTECODE="1",
               MPLCONFIGDIR=str(output / "matplotlib"), MPLBACKEND="Agg")
    command = [sys.executable, "-m", "alpha_factory.worker", str(output)]
    print(f"Running {args.strategy}; log: {output / 'run.log'}", flush=True)
    with (output / "run.log").open("w") as log:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        print(f"FAILED. See {output / 'run.log'}", file=sys.stderr)
        return result.returncode
    print(json.dumps(read_json(output / "summary.json"), ensure_ascii=False, indent=2))
    print(f"Artifacts: {output}")
    return 0


def main():
    if sys.argv[1:2] == ["evo-local"]:
        from alpha_factory.local_cli import run as run_local
        return run_local(sys.argv[2:])
    parser = argparse.ArgumentParser(description="Alpha Factory local research harness")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("evo-local", help="Evolve alpha factors locally using a direct model API")
    sub.add_parser("list", help="List strategies, evaluators and input contracts")
    audit = sub.add_parser("audit-pair-targets", help="Extract and qualify historical pair share targets")
    audit.add_argument("--run", required=True, help="Completed pairs-minute-baseline reference")
    audit.add_argument("--output", required=True, help="New audit directory")
    replay = sub.add_parser("replay-pair-targets", help="Execute target-shares-v1 with historical pair interval POV")
    replay.add_argument("--run", required=True, help="Completed reference run defining the OOS market dates")
    replay.add_argument("--targets", required=True, help="Share target Parquet")
    replay.add_argument("--compare", action="store_true", help="Compare execution with reference and independent POV")
    replay.add_argument("--output", required=True, help="New output directory")
    sub.add_parser("verify", help="Verify captured reference source hashes")
    command = sub.add_parser("run", help="Run one strategy in its own evaluator")
    command.add_argument("strategy", choices=read_json(ROOT / "config/strategies.json"))
    command.add_argument("--config")
    command.add_argument("--data-root")
    command.add_argument("--context", help="Minute baseline context.json")
    command.add_argument("--trials", type=int)
    command.add_argument("--output", help="New run directory; never overwritten")
    command = sub.add_parser("doctor", help="Check dependencies and connector setup without network")
    command.add_argument("--kind", choices=("bars-1m",), help="Also validate the aggregate candle route")
    command.add_argument("--source", choices=("grpc", "clickhouse"), default="grpc")
    command.add_argument("--profile-file", default="config/data.local.json")
    command = sub.add_parser("replay-minute", help="Replay saved CHMF/NLMK minute-pair OOS modes and compare with the reference run")
    command.add_argument("--run", required=True)
    command.add_argument("--output", required=True, help="New output directory")
    for command_name, default_config in (("target-weights", "target-weights"), ("target-shares", "sber-ewma")):
        targets = sub.add_parser(command_name, help=f"Generate or evaluate a {command_name} artifact")
        operations = targets.add_subparsers(dest="operation", required=True)
        if command_name == "target-shares":
            sizing = operations.add_parser("generate-rub", help="Size RUB position targets into a share bundle")
            for flag in ("bars", "config", "output"):
                sizing.add_argument("--" + flag, required=True)
            source = sizing.add_mutually_exclusive_group(required=True)
            source.add_argument("--strategy", help="Python strategy emitting target-rub-v1")
            source.add_argument("--targets", help="Saved target-rub-v1 Parquet")
            sizing.add_argument("--max-price-age-minutes", type=int, default=0,
                                help="Oldest eligible close in minutes; default requires the decision minute")
            cmd = operations.add_parser("evaluate-events", help="Replay share targets with dividends and splits")
            for flag in ("bars", "targets", "events", "config", "output"):
                cmd.add_argument("--" + flag, required=True)
        for operation in ("generate", "evaluate"):
            cmd = operations.add_parser(operation)
            cmd.add_argument("--bars", required=True, help="Minute market Parquet")
            cmd.add_argument("--output", required=True, help="New output directory")
            if operation == "generate":
                cmd.add_argument("--config", default=f"experiments/demo/{default_config}.json")
                cmd.add_argument("--strategy", help="Candidate Python file for the selected signal contract")
            else:
                cmd.add_argument("--bundle", required=True, help="Completed generation directory")
    from alpha_factory.evo import commands as evo_commands
    evo_commands.register(sub)
    from alpha_factory import research_cli
    research_cli.register(sub)
    from alpha_factory.data import cli as data_cli
    data_cli.register(sub)
    args = parser.parse_args()
    try:
        if args.command in ("evo-report", "evo-plot"):
            return evo_commands.run(args)
        if args.command == "target-shares":
            if args.operation == "generate-rub":
                from alpha_factory import ruble_targets
                return ruble_targets.run(args)
            if args.operation == "evaluate-events":
                from alpha_factory import minute_event_replay
                return minute_event_replay.run(args)
            from alpha_factory import target_shares
            if args.operation == "generate" and args.strategy is None:
                args.strategy = "strategies/target-shares/sber_ewma.py"
            return target_shares.run(args)
        if args.command == "target-weights":
            from alpha_factory import target_weights
            selector = resolve(args.config) if args.operation == "generate" else resolve(args.bundle) / "manifest.json"
            try:
                spec = read_json(selector)
            except (ValueError, OSError):
                # Let the original runner record the input failure in its run manifest.
                return target_weights.run(args)
            if spec.get("schema") == "target-weights-v2":
                from alpha_factory import calendar_targets
                if args.operation == "generate" and args.strategy is None:
                    args.strategy = "strategies/target-weights/evening_pair.py"
                return calendar_targets.run(args)
            if args.operation == "generate" and args.strategy is None:
                args.strategy = "strategies/target-weights/pair_reversion.py"
            return target_weights.run(args)
        if args.command == "replay-pair-targets":
            from alpha_factory import pair_execution_replay
            return pair_execution_replay.run(args)
        if args.command == "audit-pair-targets":
            from alpha_factory import pair_target_audit
            return pair_target_audit.run(args)
        if args.command == "replay-minute":
            from alpha_factory import minute_signals
            return minute_signals.run(args)
        if args.command in ("dataset", "series"):
            return research_cli.run(args)
        if args.command == "data":
            return data_cli.run(args)
        if args.command == "list":
            for name, item in read_json(ROOT / "config/strategies.json").items():
                print(f"{name}: {item['title']} | evaluator={item['backend']} | {item['card']}")
            return 0
        if args.command == "verify":
            print(f"PASS: {len(verify_sources()['files'])} pinned source files")
            return 0
        if args.command == "doctor":
            from alpha_factory import doctor
            return doctor.run(args)
        return run(args)
    except (ValueError, OSError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
