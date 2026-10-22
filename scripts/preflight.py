#!/usr/bin/env python
"""Validate the effective data/seed contract before starting Redis or an LLM run."""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache/matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(ROOT / ".cache"))
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src/gigaevo_core"), str(ROOT / "src/alpha_factors")]


def pool_files(pool: str) -> list[Path]:
    folder = ROOT / "src/seed_pools" / pool
    if not folder.is_dir():
        raise ValueError(f"seed pool does not exist: {folder}")
    files = sorted(p for p in folder.glob("*.py") if not p.name.startswith("_"))
    if not files:
        raise ValueError(f"seed pool is empty: {folder}")
    manifest = folder / "index.json"
    if manifest.exists():
        index = json.loads(manifest.read_text())
        actual, declared = {p.name for p in files}, set(index.get("files", []))
        if actual != declared or index.get("count", len(files)) != len(files):
            raise ValueError(f"{manifest}: files/count differ from directory; unlisted={sorted(actual-declared)[:4]}, missing={sorted(declared-actual)[:4]}")
    return files


def entrypoint(path: Path):
    code = path.read_text()
    tree = ast.parse(code, filename=str(path))
    entries = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "entrypoint"]
    if len(entries) != 1:
        raise ValueError("define exactly one def entrypoint(panel); entry_point is not the interface name")
    args = entries[0].args
    if len(args.posonlyargs) + len(args.args) != 1 or args.vararg or args.kwarg or args.kwonlyargs:
        raise ValueError("entrypoint must accept exactly one positional argument: panel")
    from factor_research.leakcheck import scan_source
    hits = scan_source(code)
    if hits:
        raise ValueError("look-ahead/static check: " + str(hits[0]))
    spec = importlib.util.spec_from_file_location("_checked_seed", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.entrypoint


def check_seeds(panel, files: list[Path], *, fitness: bool = False, calibration=None) -> tuple[list[dict], list[str]]:
    from foundation.data_schema import factor_frame
    from factor_research.leakcheck import prefix_consistency
    from alpha_factors.validate import validate
    records, failures = [], []
    for path in files:
        try:
            fn = entrypoint(path)
            output = factor_frame(panel, fn(panel))
            replay = prefix_consistency(fn, panel)
            if not replay["ok"]:
                raise ValueError(f"prefix replay failed: {replay}")
            if not output.notna().any().any():
                raise ValueError("alpha returned no finite values; check history length and required columns")
            record = {"seed": path.name, "ok": True}
            if int(os.getenv("ALPHA_CELL_CAPACITY", "1")) > 1:
                from alpha_runtime.cell_archive import signal_signature, usable
                if not usable(signal_signature(output)):
                    raise ValueError("cell archive needs >=64 finite, nonconstant sampled train ranks; "
                                     "check history/universe or use --cell-capacity 1")
            if fitness or calibration is not None:
                record["metrics"] = validate(panel, output, strict=True)
                if calibration is not None:
                    from foundation.seed_grid import measurement
                    calibration.append(measurement(path.name, record["metrics"], output))
                if fitness and not record["metrics"]["is_valid"]:
                    raise ValueError(f"objective evaluation rejected seed (coverage={record['metrics'].get('coverage')}); check liquid universe and history")
            records.append(record)
            print(f"OK {path.name}", flush=True)
        except Exception as exc:
            message = f"{path.name}: {type(exc).__name__}: {exc}"
            records.append({"seed": path.name, "ok": False, "error": message})
            failures.append(message)
            print(f"FAIL {message}", flush=True)
    return records, failures


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", type=Path)
    ap.add_argument("--seeds", help="override the configured pool")
    ap.add_argument("--panel-dir", help="override the configured panel")
    ap.add_argument("--contour", choices=("daily", "intraday_hour"))
    ap.add_argument("--evaluate", "--fitness", dest="fitness", action="store_true", help="also compute each seed's objective score")
    ap.add_argument("--data-only", action="store_true")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--calibrate-grid", type=Path, help="save a frozen seed grid using only the training context")
    ap.add_argument("--grid-limits", default="[8,10,6]", help="maximum adaptive resolutions, JSON list")
    a = ap.parse_args()
    from run_config import read_config, apply_environment
    config = read_config(a.config) if a.config else {}
    if a.config:
        apply_environment(config)
    if a.panel_dir:
        os.environ["ALPHA_PANEL_DIR"] = a.panel_dir
    if a.contour:
        os.environ["ALPHA_EVAL_RESAMPLE"] = "1h" if a.contour == "intraday_hour" else "1d"
        os.environ["ALPHA_EVAL_LAG"] = "decide_t_trade_t1_open" if a.contour == "intraday_hour" else "decide_t_trade_t1_close"
        os.environ["ALPHA_ANNUAL_BARS"] = "2458" if a.contour == "intraday_hour" else "252"
    pool = a.seeds or (config.get("evolution") or {}).get("seeds", "alpha_448")
    from foundation.panel_loader import load_panel, _PANEL_DIR
    from foundation.data_schema import validate_panel
    from foundation.splits import TRAIN_END, VAL_START, VAL_END
    from alpha_factors.context import build_context
    from alpha_pipeline.builder import PrefixReplayPipelineBuilder  # verify the shipped runtime target
    try:
        from foundation.panel_contract import verify_certificate
        contour = "intraday_hour" if os.getenv("ALPHA_EVAL_RESAMPLE", "1d") == "1h" else "daily"
        verify_certificate(_PANEL_DIR, contour=contour, required=True)
        from foundation.costs import evaluation_costs, report_costs
        evaluation_costs()
        report_costs()
        from foundation.objective import objective_fingerprint
        objective_fingerprint()
        prefix = os.getenv("ALPHA_PANEL_EXTRA_PREFIX", "")
        extra_columns = []
        if prefix:
            from foundation.nhf import extra_metadata
            _, extra_columns = extra_metadata(_PANEL_DIR, prefix)
        from foundation.strategy_config import load_strategy
        load_strategy(os.environ.get("ALPHA_STRATEGY_CONFIG", str(ROOT / "configs/variants/finale.yaml")))
        for part, lo, hi in (("train", None, TRAIN_END), ("val", VAL_START, VAL_END)):
            panel = load_panel(part)
            validate_panel(panel, source=str(_PANEL_DIR / f"{part}.parquet"))
            if extra_columns and (set(extra_columns) - set(panel.columns)):
                raise ValueError(f"{part}: missing declared extra columns")
            if extra_columns and not panel[extra_columns].notna().any().any():
                raise ValueError(f"{part}: extra columns have no observed values")
            dates = panel.index.get_level_values("begin")
            if dates.max().normalize() > hi or (lo is not None and dates.min().normalize() < lo):
                raise ValueError(f"{part}: dates outside configured partition boundaries")
        panel = build_context()
        if panel.empty:
            raise ValueError("evaluation panel is empty after applying dates and excluded windows")
        print(f"panel OK: {panel.shape}, {panel.index.get_level_values('secid').nunique()} securities; holdout not evaluated")
        if a.data_only and a.calibrate_grid:
            raise ValueError("--data-only and --calibrate-grid are incompatible")
        calibration = [] if a.calibrate_grid else None
        files = [] if a.data_only else pool_files(pool)
        records, failures = check_seeds(panel, files, fitness=a.fitness, calibration=calibration)
        if a.calibrate_grid and not failures:
            from foundation.seed_grid import calibrate, save_grid
            from foundation.panel_contract import sha256
            grid = calibrate(calibration, a.grid_limits, source={
                "pool": pool, "seeds_sha256": {p.name: sha256(p) for p in files},
                "partition": "train", "first_bar": str(panel.index.get_level_values('begin').min()),
                "last_bar": str(panel.index.get_level_values('begin').max())})
            save_grid(a.calibrate_grid, grid)
            print(f"grid: {grid['resolutions']}; distinct seeds={grid['effective_seeds']}; "
                  f"occupied={grid['occupied_seed_cells']}; fallback={grid['fallback']}")
    except (ValueError, OSError, ImportError, KeyError) as exc:
        print(f"preflight failed: {exc}", file=sys.stderr)
        return 1
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps({"pool": pool, "panel": str(_PANEL_DIR), "seeds": records,
                                     "ok": not failures}, indent=2, ensure_ascii=False) + "\n")
    print(f"preflight: {len(records)-len(failures)}/{len(records)} seeds OK; objective_evaluation={'on' if a.fitness or a.calibrate_grid else 'off'}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
