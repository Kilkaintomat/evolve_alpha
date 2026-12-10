"""Build an isolated B2 portfolio from the admitted code of a completed run."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import pandas as pd
import yaml

from refresh_plots import ROOT, run_env


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    draft.replace(path)


def admitted(data):
    items = data.get("admitted", data.get("library", []))
    if not isinstance(items, list) or not items:
        raise ValueError("Stage 2 admitted no factors")
    ids = [i.get("id") or i.get("short_id") if isinstance(i, dict) else i for i in items]
    for ident in ids:
        if not isinstance(ident, str) or not ident or ident in (".", "..") or any(c in ident for c in "/\\:"):
            raise ValueError("Invalid factor ID in stage 2 selection")
    if "n_admitted" in data and int(data["n_admitted"]) != len(ids):
        raise ValueError("Stage 2 factor count and IDs disagree")
    if len(set(ids)) != len(ids):
        raise ValueError("Repeated stage 2 factor ID")
    return ids


def archived(run):
    status = read(run / "run_status.json")
    if any(status.get(k) != 0 for k in ("evolution_exit_code", "export_exit_code")):
        raise ValueError("Finish the evolution and elite export before final selection")
    meta = read(run / "run_meta.json")
    selection = read(run / "selection_no_cluster.json")
    ids = admitted(selection)
    experiment = int(meta["exp_id"])
    if run.name != f"exp_{experiment}" or int(selection.get("exp", experiment)) != experiment:
        raise ValueError("Archive and selection experiment IDs disagree")
    report = read(run / "stage2_report.json")
    if set(admitted(report)) != set(ids):
        raise ValueError("Stage 2 report and final admission disagree")
    codes = {key: (run / "all_elites" / key / "strategy.py").read_text(encoding="utf-8-sig") for key in ids}

    # The calendar, cost and universe modules read settings when first imported.
    env = run_env(run)
    for key in list(os.environ):
        if key.startswith("ALPHA_") and key not in env:
            del os.environ[key]
    os.environ.update(env)
    sys.path[:0] = env["PYTHONPATH"].split(os.pathsep)
    return meta, selection, report, codes, {}, run / "finale_config.yaml"


def select(run, mode, output, demo_fallback=False):
    run = run.resolve()
    output = output.resolve() if output else None
    os.chdir(ROOT)
    local = (run / "state.json").is_file() and not (run / "run_meta.json").is_file()
    if demo_fallback and not local:
        raise ValueError("--demo-fallback applies only to local synthetic runs")
    if not local:
        inputs = archived(run)
    if output:
        dest = output.resolve()
        dest.mkdir(parents=True, exist_ok=False)
    else:
        base = run / "final_select"
        base.mkdir(exist_ok=True)
        dest = Path(tempfile.mkdtemp(prefix="run-", dir=base))
    if local:
        from local_admission import prepare
        try:
            inputs = prepare(run, dest, demo_fallback)
        except (ValueError, KeyError, OSError) as error:
            save(dest / "manifest.json", dict(status="failed", source_run=str(run), reason=str(error)))
            raise
    meta, selection, report, codes, provenance, config_path = inputs
    experiment = int(meta["exp_id"])
    ids = admitted(selection)
    import stage_finale
    from foundation.strategy_config import load_strategy
    load_strategy(config_path)
    config = yaml.safe_load(config_path.read_bytes())
    rule = config["strategy"]["selection"]
    if mode != "run":
        rule["mode"] = "all_admitted" if mode == "all" else "monthly_top"
        if mode != "all":
            rule["correlation"] = "tails" if mode == "tails" else "full"
    revision = None
    if shutil.which("git"):
        proc = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True)
        if proc.returncode == 0:
            revision = proc.stdout.strip()
    manifest = dict(status="building", experiment=experiment, source_run=str(run), engine_commit=revision,
                    **provenance, panel_dir=os.environ["ALPHA_PANEL_DIR"], observation="train_val", mode=mode, selection=rule,
                    stage2_gates=report.get("gates"), source_config_sha256=hashlib.sha256(config_path.read_bytes()).hexdigest(),
                    factors_sha256={key: hashlib.sha256(code.encode()).hexdigest() for key, code in codes.items()})
    save(dest / "manifest.json", manifest)
    try:
        cfg = dest / "finale_config.yaml"
        cfg.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")
        save(dest / "selection_no_cluster.json", selection)
        save(dest / "run_meta.json", dict(exp_id=experiment, fitness=meta["fitness"],
             fitness_book=meta.get("fitness_book", "b1"), portfolio_oos=False))
        rc = stage_finale.main(["--exp", str(experiment), "--config", str(cfg), "--final-book", "b2"],
                               exp_dir=dest, factor_codes=codes)
        finale = dest / "finale"
        result = read(finale / "status.json")
        if rc or result.get("status") != "ok":
            raise ValueError(result.get("reason", "B2 portfolio calculation failed"))
        if (result.get("execution_book") != "b2" or result.get("observed_oos") is not False
                or result.get("selection_mode") != rule["mode"] or set(read(finale / "signs.json")["signs"]) != set(ids)):
            raise ValueError("B2 execution disagrees with the archived selection")
        journals = read(finale / "journals.json").values()
        journal = next((j for j in ("portfolio_1_net", "portfolio_1_gross") if j in journals), None)
        if journal is None:
            raise ValueError("B2 calculation has no primary journal")
        daily = pd.read_parquet(finale / journal / "daily.parquet")
        stamp = daily.index[-1]
        nav, cash = daily.loc[stamp, ["equity", "cash"]]
        positions = pd.read_parquet(finale / journal / "positions.parquet")
        last = positions.loc[positions.date == stamp].copy()
        if nav <= 0 or not math.isclose(cash + last.value.sum(), nav, rel_tol=1e-9, abs_tol=0.01):
            raise ValueError("Closing positions and cash do not reconcile with B2 NAV")
        last["weight_nav"] = last.value / nav
        last.to_csv(dest / "last_positions.csv", index=False)
        manifest.update(status="ok", execution_book="b2", primary_journal=journal,
                        positions_as_of=stamp.isoformat(), final_nav=float(nav), final_cash=float(cash))
    except Exception as exc:
        manifest.update(status="failed", reason=str(exc))
        raise
    finally:
        save(dest / "manifest.json", manifest)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--mode", choices=("run", "all", "monthly", "tails"), default="run")
    parser.add_argument("--demo-fallback", action="store_true", help="On synthetic local data only, allow the Stage 2 leak-clean fallback if hard admission is empty")
    args = parser.parse_args()
    try:
        print(select(args.run, args.mode, args.out, args.demo_fallback))
    except (KeyError, ValueError, OSError) as error:
        parser.exit(1, f"final-select: {error}\n")
