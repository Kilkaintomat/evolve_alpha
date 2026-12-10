#!/usr/bin/env python
"""Rebuild plots from saved run settings, using the saved portfolio observation policy."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run_env(directory: Path) -> dict:
    meta = json.loads((directory / "run_meta.json").read_text())
    env = {k: v for k, v in os.environ.items() if not k.startswith("ALPHA_")}
    env.update({k: str(v) for k, v in (meta.get("runtime_env") or {}).items()})
    # Archives predating the explicit calendar traded every observed session.
    env.setdefault("ALPHA_TRADE_SATURDAY", "true")
    env.setdefault("ALPHA_TRADE_SUNDAY", "true")
    env.setdefault("ALPHA_SUNDAY_METRICS", "true")
    if (directory / "grid.json").exists():
        env["ALPHA_BEHAVIOR_KNOTS"] = str((directory / "grid.json").resolve())
    for k, v in (meta.get("constants") or {}).items():
        if k.startswith("ALPHA_") and not isinstance(v, (dict, list)):
            env[k] = str(v)
    if "ALPHA_TK_FEE" in env:
        env["ALPHA_TK_FEE_BPS"] = str(float(env["ALPHA_TK_FEE"]) * 10000)
    env.update(ALPHA_PANEL_DIR=os.environ.get("NABLA_REPLAY_PANEL_DIR") or meta["panel_dir"], ALPHA_FITNESS_METRIC=meta["fitness"],
               ALPHA_FITNESS_BOOK=meta.get("fitness_book", "b1"), ALPHA_PARTITION="train_val",
               PYTHONPATH=os.pathsep.join(map(str, (ROOT / "src", ROOT / "src/gigaevo_core"))),
               MPLCONFIGDIR=str(ROOT / ".cache/matplotlib"))
    contract = ROOT / "src/alpha_factors_run" / f"exp{meta['exp_id']}"
    if contract.is_dir():
        env["ALPHA_HELPER_DIR"] = str(contract)
        env["PYTHONPATH"] = os.pathsep.join((str(contract), env["PYTHONPATH"]))
        if meta["fitness"] == "custom":
            env["ALPHA_OBJECTIVE_FILE"] = str(contract / "custom_objective.py")
    return env


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--force", action="store_true", help="rebuild even if source signature is unchanged")
    args = ap.parse_args()
    directory = ROOT / f"experiments/exp_{args.exp}"
    out = directory / "plots"
    out.mkdir(parents=True, exist_ok=True)
    env = run_env(directory)
    signature = hashlib.sha256()
    inputs = [directory / "run_meta.json", directory / "selection_no_cluster.json", directory / "finale_config.yaml", directory / "grid.json"]
    inputs += sorted((directory / "all_elites").glob("*/*.json")) + sorted((directory / "all_elites").glob("*/strategy.py"))
    inputs += sorted((directory / "initial_seeds").glob("*.py"))
    inputs += sorted((ROOT / "scripts").glob("plot_*.py")) + [ROOT / "scripts/stage_finale.py"]
    inputs += [Path(env["ALPHA_PANEL_DIR"]) / f"{part}.parquet" for part in ("train", "val")]
    if json.loads((directory / "run_meta.json").read_text()).get("portfolio_oos"):
        inputs.append(Path(env["ALPHA_PANEL_DIR"]) / "test.parquet")
    for package in ("foundation", "factor_portfolio", "factor_research", "alpha_factors"):
        inputs += sorted((ROOT / "src" / package).glob("*.py"))
    inputs += [ROOT / "scripts/tk_postproc.py", Path(__file__)]
    for path in inputs:
        if path.exists():
            signature.update(str(path).encode())
            signature.update(path.read_bytes())
    digest = signature.hexdigest()
    status_path = out / "plot_status.json"
    if status_path.exists() and not args.force:
        prior = json.loads(status_path.read_text())
        if prior.get("signature") == digest and prior.get("ok") and prior.get("artifacts") and all((directory / p).is_file() for p in prior["artifacts"]):
            print(f"plots up to date: {out}; use --force to rebuild")
            return 0
    commands = [
        ("epochs", ["scripts/plot_epoch_metrics.py", "--archive", str(directory), "--out", str(out)]),
        ("growth", ["scripts/plot_growth_selected.py", "--exp", str(args.exp), "--out", str(out)]),
        ("finale", ["scripts/stage_finale.py", "--exp", str(args.exp)]),
    ]
    expected = {
        "epochs": [out / "objective_by_epoch.png", out / "metrics_by_epoch.png"],
        "growth": [out / "fig_growth_compare_full.png", out / "fig_growth_compare_val.png",
                   out / "initial_pool_comparison.csv", out / "curve_checks.json"],
        "finale": [directory / "finale/status.json"],
    }
    if env.get("ALPHA_REPORT_COSTS", "both") == "both":
        expected["growth"] += [out / f"fig_growth_compare_{span}_gross.png" for span in ("full", "val")]
    records, artifacts = [], []
    for name, command in commands:
        for path in expected[name]:
            path.unlink(missing_ok=True)
        if name == "growth":
            for path in out.glob("fig_growth_compare_*.pdf"):
                path.unlink()
            for path in out.glob("fig_growth_compare_*.png"):
                path.unlink()
        log = out / f"{name}_refresh.log"
        with log.open("w") as f:
            run = subprocess.run([sys.executable, *command], cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
        state = "ok" if run.returncode == 0 and all(p.is_file() for p in expected[name]) else "failed"
        reason = "" if state == "ok" else "Command failed or expected output missing; inspect log"
        if name == "finale" and run.returncode == 0 and expected[name][0].is_file():
            detail = json.loads(expected[name][0].read_text())
            state, reason = detail["status"], detail.get("reason", "")
            if state == "ok":
                expected[name] += [directory / "finale" / p for p in ("finale.png", "metrics.csv", "daily_returns.parquet", "curve_checks.json", "journals.json", "cost_attribution.csv")]
                journals = directory / "finale/journals.json"
                if journals.exists():
                    expected[name] += [directory / "finale" / subdir / f"{kind}.parquet"
                                       for subdir in json.loads(journals.read_text()).values()
                                       for kind in ("daily", "orders", "trades", "positions")]
                if not all(p.is_file() for p in expected[name]):
                    state, reason = "failed", "Finale reported success but an artifact is missing"
        records.append({"plot": name, "exit_code": run.returncode, "status": state, "reason": reason, "log": log.name})
        artifacts.extend(str(p.relative_to(directory)) for p in expected[name] if p.is_file())
        print(f"{name}: {state}; {reason}; {log}")
    ok = all(r["status"] in {"ok", "skipped"} for r in records)
    status_path.write_text(json.dumps({"signature": digest, "ok": ok, "holdout": "not evaluated", "stages": records, "artifacts": artifacts}, indent=2) + "\n")
    from report_run import report
    print(report(directory))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
