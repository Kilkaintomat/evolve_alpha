"""Prepare a stock run or export a strategy-specific parent handoff."""
from pathlib import Path
import os
import re
import subprocess
import sys
import shlex
import tempfile

import yaml
import zipfile

from alpha_runtime.evolution_brief import compose, default_alpha_brief
from evolution_seeds import collect, install_pool, json_file, save_json, seed_index, sha, verify_pool
from run_config import apply_environment, read_config

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts/evolution_prompt_builder.py"
POOLS = ROOT / "src/seed_pools"


def run(folder, manifest, dry, *, preparing=False):
    runner = manifest["runner"]
    config = folder / "run.yaml"
    if runner not in ("local", "native"):
        raise ValueError("This handoff uses the strategy's own launcher")
    cfg = read_config(config)
    name = cfg["evolution"]["seeds"]
    if not re.fullmatch(r"imported_[0-9a-f]{64}", name):
        raise ValueError("Expected a prepared seed pool")
    verify_pool(POOLS / name, manifest["seeds"])
    prompt = folder / ("pack/prompt.md" if runner == "native" else "prompt.md")
    if sha(config.read_bytes()) != manifest["config_sha256"] or sha(prompt.read_bytes()) != manifest["prompt_sha256"]:
        raise ValueError("Prepared configuration or prompt has changed")
    if runner == "local":
        cmd = [sys.executable, "-X", "utf8", str(ROOT / "scripts/run_local_evolution.py"),
               "--config", str(config), "--prompt", str(prompt), "--out", str(folder / "run"),
               "--mutations", str(manifest["mutations"])]
    else:
        if (ROOT / "experiments" / f"exp_{manifest['experiment']}").exists():
            raise ValueError(f"Experiment {manifest['experiment']} already exists")
        cmd = ["bash", str(ROOT / "scripts/run_alpha.sh"), "--config", str(config),
               "--name", str(manifest["experiment"]), "--prompt-pack", str(folder / "pack"),
               "--prompt-pack-id", manifest["pack_id"]]
    if dry:
        cmd.append("--dry-run")
    env = dict(os.environ, ALPHA_PYTHON=sys.executable, PYTHONUTF8="1")
    checked = subprocess.run(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE if preparing else None)
    if checked.returncode and checked.stdout:
        sys.stderr.buffer.write(checked.stdout)
    checked.check_returncode()


def local_prompt(cfg, brief):
    apply_environment(cfg)
    base = default_alpha_brief()
    objective = cfg["evolution"].get("fitness", "f2_ic")
    if objective != "f2_ic":
        base.objective = f"Maximize configured TRAIN fitness {objective}."
    if brief.subject:
        base.subject += " " + brief.subject
    if brief.mutable:
        base.mutable = brief.mutable
    base.constraints.extend(brief.constraints)
    return compose(base)


def prepare(args, brief):
    runner = args.runner or "local"
    sources = args.seeds or []
    if args.parent or args.pool:
        raise ValueError("For run preparation pass seed paths or pool.json through --seeds")
    if runner != "native" and (args.name is not None or args.request):
        raise ValueError("--name and --request apply to a native run")
    if args.mutations is not None and args.mutations < 0:
        raise ValueError("--mutations must be nonnegative")
    if args.name is not None and args.name < 1:
        raise ValueError("--name must be positive")
    if runner != "local" and args.mutations is not None:
        raise ValueError("--mutations applies to the local runner")
    if runner == "handoff":
        if args.config or args.panel or not sources or not (brief.subject and brief.output and brief.objective):
            raise ValueError("A strategy handoff needs --seeds and --task with subject, output and objective")
    else:
        if brief.inputs or brief.output or brief.objective:
            raise ValueError("The stock config supplies inputs, output and objective. Use --runner handoff for another strategy.")
        config = args.config or ROOT / "configs" / ("run_local.yaml" if runner == "local" else "run.yaml")
        cfg = read_config(config)
        if cfg["evolution"].get("init_from"):
            raise ValueError("Choose explicit seed sources and a config without evolution.init_from")
        sources = sources or [POOLS / cfg["evolution"].get("seeds", "alpha_448")]
    out = args.out
    if out is None or out.exists():
        raise ValueError("Choose a new --out folder for the prepared run")
    try:
        programs, origins = collect(sources, stock=runner != "handoff")
    except zipfile.BadZipFile as exc:
        raise ValueError(f"Invalid seed ZIP: {exc}") from exc
    index = seed_index(programs)
    manifest = dict(format="prepared-evolution/1", runner=runner, seeds=index,
                    sources={name: origins[digest] for name, digest in index.items()})
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp) / "prepared"
        folder.mkdir()
        if runner == "handoff":
            parents = folder / "parents"
            parents.mkdir()
            for name, digest in index.items():
                (parents / name).write_bytes(programs[digest])
            save_json(folder / "pool.json", {
                "format_version": "nabla-evolution-pool/0.2-draft", "problem": {"id": brief.subject},
                "evaluation": {"signal_contract": brief.output, "objective": brief.objective},
                "mutation_scope": brief.mutable, "constraints": brief.constraints, "datasets": [{"id": brief.inputs}] if brief.inputs else [],
                "prompt_file": "prompt.md", "parents": [
                    {"id": Path(name).stem, "program_file": "parents/" + name, "program_sha256": digest}
                    for name, digest in index.items()]})
            prompt = folder / "prompt.md"
            prompt.write_bytes(compose(brief).encode("utf-8"))
        else:
            pool = install_pool(POOLS, programs, index)
            raw = yaml.safe_load(config.read_text(encoding="utf-8-sig"))
            raw["evolution"]["seeds"] = pool.name
            if args.panel:
                raw.setdefault("data", {})["panel_dir"] = str(args.panel)
            run_config = folder / "run.yaml"
            run_config.write_text(yaml.safe_dump(raw, allow_unicode=True, sort_keys=False), encoding="utf-8")
            manifest["config_sha256"] = sha(run_config.read_bytes())
            if runner == "local":
                manifest["mutations"] = 1 if args.mutations is None else args.mutations
                prompt = folder / "prompt.md"
                prompt.write_bytes(local_prompt(read_config(run_config), brief).encode("utf-8"))
            else:
                pack = folder / "pack"
                ids = [int(p.name[4:]) for p in (ROOT / "experiments").glob("exp_*") if p.name[4:].isdigit()]
                manifest["experiment"] = args.name if args.name is not None else max(ids, default=0) + 1
                command = [sys.executable, "-X", "utf8", str(BUILDER), "prepare",
                           "--config", str(run_config), "--out", str(pack)]
                for flag, path in (("--request", args.request), ("--task", args.task)):
                    if path:
                        command.extend([flag, str(path)])
                subprocess.run(command, cwd=ROOT, check=True)
                manifest["pack_id"] = json_file(pack / "manifest.json")["pack_id"]
                prompt = pack / "prompt.md"
        manifest["prompt_sha256"] = sha(prompt.read_bytes())
        if runner != "handoff":
            run(folder, manifest, dry=True, preparing=True)
        save_json(folder / "prepared.json", manifest)
        if out.exists():
            raise ValueError(f"Output already exists: {out}")
        folder.rename(out)
    print(f"{len(index)} unique seed(s); {runner}; {out / 'prepared.json'}")
    if runner == "handoff":
        print(f"Strategy handoff: {out / 'pool.json'}")
    else:
        print(f"Pool: {pool}\nPrompt: {out / prompt.relative_to(folder)}")
        if runner == "local":
            print(f"Dry-run passed; maximum model requests: {manifest['mutations']}")
        else:
            print(f"Dry-run passed; experiment: {manifest['experiment']}; pack ID: {manifest['pack_id']}")
        command = [sys.executable, "-X", "utf8", str(BUILDER), "launch", "--prepared", str(out)]
        if os.name == "nt":
            print("Launch: & " + " ".join("'" + arg.replace("'", "''") + "'" for arg in command))
        else:
            print("Launch: " + shlex.join(command))
