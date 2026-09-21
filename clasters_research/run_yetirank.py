#!/usr/bin/env python
"""Run the optional YetiRank arm on the existing CPCV clustering design.

Usage (from repository root, after environment installation):
  PYTHONPATH=src:clasters_research/src clasters_research/.runtime/venv/bin/python \
      clasters_research/run_yetirank.py --plan --scope full
  PYTHONPATH=src:clasters_research/src clasters_research/.runtime/venv/bin/python \
      clasters_research/run_yetirank.py --run-id cpcv_yr_01 --scope full --confirm-full
"""
from __future__ import annotations

import argparse
import copy
import json
import os

from clasters import config as config_mod
from clasters.cpcv_adapters import register_builtins
from clasters.cpcv_cli import cells_for, plan
from clasters.cpcv_yetirank import YETIRANK_PARAMS, register_yetirank
from clasters.progress import ProgressDisplay


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Optional CatBoost YetiRank arm over the frozen CPCV clustering design")
    ap.add_argument("--run-id", help="new output name, for example cpcv_yr_01")
    ap.add_argument("--scope", choices=("smoke", "full"))
    ap.add_argument("--confirm-full", action="store_true",
                    help="explicit acknowledgement of the 2,016 model fits in full scope")
    ap.add_argument("--workers", default="auto",
                    help="model fits computed in parallel; auto = CPU cores capped at 8")
    action = ap.add_mutually_exclusive_group()
    action.add_argument("--plan", action="store_true", help="print plan only; do not read data")
    action.add_argument("--check-inputs", action="store_true",
                        help="load and validate bundled inputs without fitting models")
    action.add_argument("--status", action="store_true", help="show progress for an existing run")
    return ap


def resolve_workers(value: str) -> int:
    """CatBoost scales poorly across threads; independent fits scale almost linearly."""
    if value in (None, "", "auto"):
        return max(1, min(os.cpu_count() or 1, 8))
    try:
        workers = int(value)
    except ValueError:
        raise SystemExit("--workers takes a positive integer or 'auto'")
    if workers < 1:
        raise SystemExit("--workers must be at least 1")
    return workers


def main() -> int:
    args = parser().parse_args()
    if args.status:
        if not args.run_id:
            raise SystemExit("--status requires --run-id")
        from clasters import cpcv_runner as runner
        state = runner.status(runner.run_root(args.run_id))
        state["progress_percent"] = round(100.0 * state["complete"] / state["planned"], 2)
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0
    if not args.scope:
        raise SystemExit("--scope is required")
    if not args.plan and not args.check_inputs and not args.run_id:
        raise SystemExit("--run-id is required for a model run")
    if args.scope == "full" and not args.plan and not args.check_inputs and not args.confirm_full:
        raise SystemExit("full run requires --confirm-full")

    base_cfg = config_mod.load()
    errors = config_mod.validate_config(base_cfg)
    if errors:
        raise SystemExit("invalid base config: " + "; ".join(errors))
    cfg = copy.deepcopy(base_cfg)
    cfg["cpcv"]["combiner"] = ["yetirank"]
    cfg["cpcv"]["yetirank"] = {
        "purpose": "optional third combiner; same CPCV geometry and cluster outputs",
        "params": YETIRANK_PARAMS,
        "train_policy": "fit only on each purged train fold; no test-fragment tuning",
        "dependency": "catboost==1.2.10",
    }
    cells = cells_for(cfg, args.scope)
    workers = resolve_workers(args.workers)
    payload = plan(cfg, ["yetirank"], cells)
    payload["yetirank"] = cfg["cpcv"]["yetirank"]
    payload["estimated_model_fits"] = payload["expected_adapter_fits"]
    payload["workers"] = workers
    payload["cpu_cores"] = os.cpu_count()
    payload["catboost_threads_per_worker"] = os.environ.get(
        "YETIRANK_THREADS", f"auto ({max(1, min(8, (os.cpu_count() or 1) // workers))} "
        f"when {workers} fits run together)")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if args.plan:
        return 0

    register_builtins()
    register_yetirank()
    from clasters import cpcv_runner as runner
    from clasters.orchestrator import validate_environment
    from clasters.cpcv_data import load_history

    validate_environment(base_cfg)
    display = ProgressDisplay()
    fold, t1, hashes, panel = load_history(
        cfg,
        progress=display.message,
        wide_progress=lambda done, total, fid: display.update("data", done, total, fid),
    )
    if args.check_inputs:
        summary = {
            "state": "PASS",
            "feature_rows": len(fold.features),
            "factors": len(fold.features.columns),
            "dates": len(fold.features.index.get_level_values("begin").unique()),
            "input_files_hashed": len(hashes),
            "holdout_loaded": False,
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    root = runner.run(cfg, fold, t1, methods=["yetirank"], cells=cells,
                      run_id=args.run_id, input_hashes=hashes, panel=panel,
                      progress=display.message,
                      atom_progress=lambda done, total, name: display.update(
                          "models", done, total, name),
                      report_progress=lambda done, total, name: display.update(
                          "reports", done, total, name),
                      workers=workers)
    print(json.dumps(runner.status(root), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
