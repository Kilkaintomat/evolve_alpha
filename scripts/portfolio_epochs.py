"""Score immutable epoch inputs serially using the normal admission and finale stages."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import traceback

from alpha_runtime.reproducibility import write_json


def development_windows(dates):
    """Realized portfolio returns on the configured fitness and admission bars."""
    import pandas as pd
    from foundation.block_geometry import BlockGeometry
    from foundation.eval_protocol import trim_window_tail
    from foundation.splits import GATE_START, GATE_END, SIM_START, TRAIN_END, VAL_END, VAL_START

    geometry = BlockGeometry.from_env()
    end = os.getenv("ALPHA_FITNESS_END", str(TRAIN_END))
    end = pd.Timestamp(end) if end else VAL_END
    if not geometry.is_cutout and (end, GATE_START, GATE_END) == (TRAIN_END, VAL_START, VAL_END):
        return {}  # The ordinary finale CSV already contains these windows.
    dates = dates[dates.normalize() <= VAL_END]
    inside = trim_window_tail(dates[(dates >= SIM_START) & (dates <= end)])
    if geometry.is_cutout:
        return {"IS": inside[~geometry.hidden(inside)], "VAL": geometry.gate_dates(dates)}
    return {"IS": inside, "VAL": trim_window_tail(dates[(dates >= GATE_START) & (dates <= GATE_END)])}


def evaluate(run, snapshot, dest, exp, gates, cache, portfolios):
    import run_stage2
    import stage_finale

    if "capture_error" in snapshot:
        raise RuntimeError(snapshot["capture_error"])
    factors = snapshot["factors"]
    meta = {"programs_stored": snapshot["programs_stored"],
            "valid_sharpes_annualized": [f["metrics"].get("sharpe", 0.) for f in factors]}
    shutil.copyfile(run / "run_meta.json", dest / "run_meta.json")
    for name in ("run_config.yaml", "finale_config.yaml"):
        if (run / name).is_file():
            shutil.copyfile(run / name, dest / name)
    args = ["--exp", str(exp)]
    admitted, funnel = [], {}
    if factors:
        run_stage2.main([*args, "--gates", gates, "--book", "long_only"], out_dir=dest,
                        archive=(factors, meta), factor_cache=cache)
        report_path = dest / ("stage2_report_strong.json" if gates == "strong" else "stage2_report.json")
        report = json.loads(report_path.read_text())
        admitted, funnel = report["admitted"], report["funnel"]
    write_json(dest / "selection_no_cluster.json", {"admitted": admitted, "n_admitted": len(admitted)})
    codes = {row["id"]: row["code"] for row in factors}
    # Same frozen run and same ordered signals give identical trades. Reuse the native
    # metrics and journals without rerunning the simulator or storing a second copy.
    key = tuple((fid, codes[fid]) for fid in admitted)
    if key in portfolios:
        def link_or_copy(src, dst):
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)
        shutil.copytree(portfolios[key], dest / "finale", copy_function=link_or_copy)
    else:
        rc = stage_finale.main([*args, "--config", str(run / "finale_config.yaml")],
                               exp_dir=dest, factor_codes=codes, development_windows=development_windows)
        if rc:
            raise RuntimeError(f"finale returned {rc}")
    result = json.loads((dest / "finale/status.json").read_text())
    summary = {"epoch": snapshot["epoch"], "programs_stored": meta["programs_stored"],
               "valid_candidates": len(factors), "admitted": len(admitted),
               "status": result["status"] if admitted else "no_admitted", "reason": result.get("reason"), "gates": gates, "funnel": funnel,
               "test_data_opened": result.get("observed_oos", False), "feeds_evolution": False}
    write_json(dest / "summary.json", summary)
    return key


def write_curve(root):
    import pandas as pd
    from stage_finale import FIT_LABEL, VAL_LABEL

    rows = []
    paths = {p.stem: p for p in (root / "errors").glob("*.json")}
    paths.update({p.parent.name.removeprefix("epoch_"): p for p in root.glob("epoch_*/summary.json")})
    for _, path in sorted(paths.items()):
        s = json.loads(path.read_text())
        point = dict(epoch=s["epoch"], n_trials=s.get("programs_stored"), archive_size=s.get("valid_candidates"),
                     admitted=s.get("admitted"), status=s["status"], reason=s.get("reason"))
        rows.append(point)
        metrics = path.parent / "finale/metrics.csv"
        if not metrics.exists():
            continue
        frame = pd.read_csv(metrics)
        journals = json.loads((metrics.parent / "journals.json").read_text())
        for (name, costs), data in frame.groupby(["сигнал", "cost_mode"], sort=False):
            series = journals[name]  # stable across changes to the admitted factor count
            data = data.set_index("окно")
            fit, val = ("IS", "VAL") if "IS" in data.index else (FIT_LABEL, VAL_LABEL)
            for metric in data.drop(columns=["сигнал", "cost_mode"]):
                inside = data.loc[fit, metric]
                prefix = f"{series}.{metric}."
                ratio_defined = inside > 0 or (metric == "MDD, %" and inside < 0)
                point[prefix + "is"] = inside
                for role, label in (("val", val), ("oos", "OOS")):
                    if label in data.index:
                        outside = data.loc[label, metric]
                        point[prefix + role] = outside
                        point[prefix + role + "_over_is"] = outside / inside if ratio_defined else None
                        if role == "val":
                            point[prefix + "val_minus_is"] = outside - inside
            if series in ("portfolio_1_net", "portfolio_1_gross") and (
                costs == "net" or "evolution_sharpe" not in point
            ):
                point.update(evolution_sharpe=data.loc[fit, "Sharpe"],
                             admission_sharpe=data.loc[val, "Sharpe"], primary_cost_mode=costs)
    # evo-report consumes this existing path and one row per completed observation.
    monitor = root.parent / "monitor"
    monitor.mkdir(exist_ok=True)
    tmp = monitor / "quality_curve.tmp"
    frame = pd.DataFrame(rows) if rows else pd.DataFrame(columns=["epoch", "status"])
    frame.to_csv(tmp, index=False)
    tmp.replace(monitor / "quality_curve.csv")


def watch(run, exp, gates, pid):
    root = run / "portfolio_epochs"
    root.mkdir(exist_ok=True)
    with (root / ".worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return process_inputs(root, run, exp, gates, pid)


def process_inputs(root, run, exp, gates, pid):
    cache, portfolios, seen = {}, {}, set()
    failed = False
    while True:
        # Check liveness before scanning so a final input published just before exit is read.
        try:
            os.kill(pid, 0)
            running = True
        except ProcessLookupError:
            running = False
        for path in sorted((root / "inputs").glob("*.json")):
            if path in seen:
                continue
            seen.add(path)
            output = root / f"epoch_{path.stem}"
            if output.is_dir():
                continue
            try:
                with tempfile.TemporaryDirectory(dir=root) as temp:
                    stage = Path(temp) / "result"
                    stage.mkdir()
                    key = evaluate(run, json.loads(path.read_text()), stage, exp, gates, cache, portfolios)
                    stage.rename(output)
                    portfolios.setdefault(key, output / "finale")
                (root / "errors" / path.name).unlink(missing_ok=True)
            except (Exception, SystemExit) as exc:
                traceback.print_exc()
                write_json(root / "errors" / path.name,
                           {"epoch": int(path.stem), "status": "failed", "reason": str(exc)})
                failed = True
            write_curve(root)
        if not running:
            write_curve(root)
            return int(failed)
        time.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exp", type=int, required=True)
    parser.add_argument("--gates", required=True)
    parser.add_argument("--engine-pid", type=int, required=True)
    args = parser.parse_args()
    raise SystemExit(watch(Path("experiments") / f"exp_{args.exp}", args.exp, args.gates, args.engine_pid))
