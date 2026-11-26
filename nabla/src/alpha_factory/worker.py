"""Adapters preserve the captured upstream evaluators and run-local outputs."""
from dataclasses import asdict
from contextlib import contextmanager
from datetime import datetime, timezone
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import time
import traceback
import math

from .cli import ROOT, read_json, resolve, sha256, verify_sources, write_json


@contextmanager
def record_studies(output):
    """Observe original Optuna studies without changing objectives or samplers."""
    import optuna
    original = optuna.create_study
    studies = []
    def create(*args, **kwargs):
        study = original(*args, **kwargs)
        studies.append(study)
        return study
    optuna.create_study = create
    try:
        yield
    finally:
        optuna.create_study = original
        write_json(output / "optimization.json", [
            {"index": i, "directions": [d.name for d in study.directions], "trials": [
                {"number": t.number, "state": t.state.name, "parameters": t.params,
                 "values": None if t.values is None else [v if math.isfinite(v) else None for v in t.values],
                 "nonfinite_value": t.values is not None and any(not math.isfinite(v) for v in t.values)}
                for t in study.trials]} for i, study in enumerate(studies)])


def plot_equity(output, dates, values, label):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(dates, values, linewidth=1.4)
    ax.set(xlabel="Date", ylabel=label, title="Demo smoke — CHMF / NLMK")
    ax.grid(alpha=0.25)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(output / "equity.png", dpi=140)
    plt.close(fig)


def input_files(spec):
    config = spec["config"]
    root = resolve(config["data_root"])
    if spec["backend"] == "paris-alpha":
        pairs = config["pairs"]
        if not pairs or any(len(p) != 2 or any(not s.isalnum() for s in p) for p in pairs):
            raise ValueError("pairs must contain two plain instrument symbols")
        names = {s.lower() + ".xlsx" for p in pairs for s in p}
        names.update(["mcftrr.xlsx", "ruonia-3.xlsx", "dividends.feather"])
        files = sorted(root / n for n in names)
        if config.get("features"):
            feature = resolve(config["features"])
            provenance = read_json(feature.with_suffix('.manifest.json'))
            if provenance.get('status') != 'complete' or provenance.get('output_sha256') != sha256(feature):
                raise ValueError('Feature file incomplete or modified')
            files.extend([feature, feature.with_suffix('.manifest.json')])
        if (root / 'dataset.manifest.json').exists():
            from .daily_data import verify_version
            verify_version(root, names)
            files.append(root / 'dataset.manifest.json')
        return files
    context = resolve(config["context"])
    info = read_json(context)
    dates = info["eligible_dates"]
    count = config["days"]
    if type(count) is not int or not 260 <= count <= len(dates):
        raise ValueError("minute demo needs IS240 plus at least OOS20")
    for ds in (dates, info["source_dates"]):
        if ds != sorted(set(ds)) or any(not "20140101" <= d <= "20241231" for d in ds):
            raise ValueError("minute input must stay in development 2014–2024")
    years = sorted({d[:4] for d in dates[:count]})
    return [context] + [root / s / (y + ".csv") for s in ("CHMF", "NLMK") for y in years]


def daily(spec, output):
    settings = spec["config"]
    os.environ["ALPHA_FACTORY_RUN_ROOT"] = str(output)
    os.environ["ALPHA_FACTORY_DATA_ROOT"] = str(resolve(settings["data_root"]))
    sys.path[:0] = [str(ROOT / "backtests/paris-alpha/reference"),
                    str(ROOT / "strategies/paris-alpha/reference")]
    import config
    # Set the active universe before upstream from-config imports bind it.
    config.PAIRS = settings["pairs"]
    from backtest_functions.backtest_engine import run_backtest
    from .candidates import candidate_hook
    with candidate_hook(settings):
        result = run_backtest(
            settings["pairs"], strategy_type=spec["strategy_type"], use_cache=False,
            output_filename="portfolio.xlsx", signals_dir=str(output / "data/signals"),
            start_date=settings["start_date"], end_date=settings["end_date"],
            optuna_trials=settings["trials"], signal_workers=1,
        )
    if result is None or result.empty:
        raise ValueError("upstream returned no portfolio result")
    from signal_functions.cache_utils import build_signal_cache_path
    import pandas as pd
    for left, right in settings["pairs"]:
        cache = build_signal_cache_path(str(output / "data/signals"), left, right, spec["strategy_type"], False)
        if not Path(cache).is_file() or pd.read_feather(cache).empty:
            raise ValueError("missing signals for requested pair")
    from .performance import daily_performance
    daily_performance(result, output, spec)
    result.to_csv(output / "portfolio.csv", index=False)
    plot_equity(output, result.date, result.capital_end, "Portfolio capital, RUB")
    signals = [f"{a.lower()}_{b.lower()}_signal" for a, b in settings["pairs"]]
    return {
        "rows": len(result), "first_date": str(result.date.min()), "last_date": str(result.date.max()),
        "nonzero_signal_days": int((result[signals] != 0).any(axis=1).sum()),
        "final_capital": float(result.capital_end.iloc[-1]),
        "commission_total": float(result.daily_commission.sum()),
        "evaluation": "original-daily-portfolio", "pairs": settings["pairs"],
        "settings": {name: getattr(config, name) for name in ["INITIAL_WINDOW", "STEP", "PERFORMANCE_WINDOW",
            "COMMISSION_BPS", "RUONIA_LAG_DAYS", "DIVIDEND_MATURITY_DAYS", "INITIAL_CAPITAL",
            "MAX_NET_STOCK_EXPOSURE", "ALLOCATION_POLICY", "PAIR_WEIGHT_CAP"]},
    }


def minute(spec, output):
    settings = spec["config"]
    sys.path.insert(0, str(ROOT / "backtests/pairs-minute/reference"))
    from alpha_pairs_candles.inputs import load_pair, reference_config
    from alpha_pairs_candles.callbacks import evaluate_source
    import optuna
    import pandas as pd
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    days, actions, frames = load_pair(resolve(settings["data_root"]), resolve(settings["context"]),
        count=settings["days"], spread_bps=settings["spread_bps"], include_frames=True)
    from .minute_signals import observe_oos
    import numpy as np
    source = (ROOT / spec["candidate"]).read_text()
    if "entry_sigma" in settings:
        # The hash-pinned upstream candidate declares its first Optuna trial in source.
        # Materialize only this default so replay keeps the original signal and evaluator code.
        default = '"c_in": 1.0'
        if source.count(default) != 1:
            raise ValueError("Pinned candidate entry default changed")
        source = source.replace(default, f'"c_in": {float(settings["entry_sigma"])}')
        (output / "candidate.py").write_text(source)
    with observe_oos(days) as (packets, traces):
        result = evaluate_source(source, days, frames, reference_config(),
            actions=actions, trials=settings["trials"], seed=settings["seed"], spread_bps=settings["spread_bps"])
    if "entry_sigma" in settings and any(
        window["selected_parameters"]["c_in"] != settings["entry_sigma"] for window in result["windows"]
    ):
        raise ValueError("Requested entry_sigma was not applied in every walk-forward window")
    pd.concat(packets, ignore_index=True).to_parquet(output / "signals.parquet", index=False)
    np.savez_compressed(output / "minute-traces.npz", **traces)
    # This fixed baseline has no macro dependency; do not silently supply invented macro values.
    write_json(output / "walk-forward.json", result)
    pd.DataFrame(result["daily"]).drop(columns=["positions_by_minute"], errors="ignore").to_csv(output / "daily.csv", index=False)
    plot_equity(output, pd.to_datetime([d["day"] for d in result["daily"]]),
                [d["marked_pl"] for d in result["daily"]], "Marked P/L, RUB")
    return {"evaluation": "original-candle-wf24020", "input_days": len(days),
        "oos_days": len(result["daily"]), "windows": len(result["windows"]),
        "final_marked_pl": result["final_marked_pl"], "sampled_drawdown": result["sampled_drawdown"],
        "commission_total": result["total_commissions"], "settings": asdict(reference_config()),
        "entry_sigma_by_window": [w["selected_parameters"]["c_in"] for w in result["windows"]],
        "macro_sidecar": "not required by pairs-minute-baseline"}


def main():
    output = Path(sys.argv[1]).resolve()
    spec = read_json(output / "request.json")
    start = time.monotonic()
    manifest = {"schema_version": 1, "status": "running", "started_at": datetime.now(timezone.utc).isoformat(),
        "strategy_id": spec["strategy_id"], "backend": spec["backend"], "request": spec,
        "python": sys.version}
    try:
        manifest["dependencies"] = {n: importlib.metadata.version(n) for n in
            ["numpy", "pandas", "optuna", "pyarrow", "numba", "cloudpickle", "openpyxl", "matplotlib"]}
        manifest["source_manifest"] = verify_sources()
        manifest["adapter_hashes"] = {str(p.relative_to(ROOT)): sha256(p) for p in sorted((ROOT / 'src/alpha_factory').glob('*.py'))}
        files = input_files(spec)
        manifest["inputs"] = {str(p): sha256(p) for p in files}
        candidate_path = resolve(spec['config']['candidate']) if spec['config'].get('candidate') else None
        if candidate_path:
            manifest['candidate'] = {'path':str(candidate_path),'sha256':sha256(candidate_path)}
            (output/'candidate.py').write_bytes(candidate_path.read_bytes())
        write_json(output / "manifest.json", manifest)
        with record_studies(output):
            summary = (daily if spec["backend"] == "paris-alpha" else minute)(spec, output)
        if manifest["inputs"] != {str(p): sha256(p) for p in files}:
            raise ValueError("inputs changed while running")
        if candidate_path and sha256(candidate_path) != manifest['candidate']['sha256']:
            raise ValueError('Candidate changed while running')
        verify_sources()
        if manifest['adapter_hashes'] != {str(p.relative_to(ROOT)): sha256(p) for p in sorted((ROOT / 'src/alpha_factory').glob('*.py'))}:
            raise ValueError('Harness code changed while running')
        summary.update(strategy_id=spec["strategy_id"], purpose=spec["config"]["purpose"])
        write_json(output / "summary.json", summary)
        if spec["backend"] != "paris-alpha":
            (output / "report.md").write_text(
            f"# {spec.get('title', spec['strategy_id'])}\n\n"
            f"Entry thresholds (σ) by OOS window: {summary['entry_sigma_by_window']}.\n\n"
            f"Marked PnL: {summary['final_marked_pl']:,.2f} RUB. "
            f"Sampled drawdown: {summary['sampled_drawdown']:,.2f} RUB. "
            f"Commissions: {summary['commission_total']:,.2f} RUB.\n\n"
            f"Purpose: {spec['config']['purpose']}. This run verifies integration, not alpha quality.\n\n"
            "![Equity](equity.png)\n\n"
            "Inputs, versions and status: [manifest](manifest.json). "
            "Results: [summary](summary.json). Trials: [optimization](optimization.json).\n",
            encoding="utf-8")
        if spec["strategy_id"] == "pairs-minute-baseline":
            from .minute_signals import SCHEMA
            manifest["signal_schema"] = SCHEMA
        manifest["artifacts"] = {str(p.relative_to(output)): sha256(p) for p in sorted(output.rglob('*'))
            if p.is_file() and p.name not in {'manifest.json', 'run.log'} and 'matplotlib' not in p.parts}
        manifest["status"] = "complete"
    except Exception as error:
        manifest.update(status="failed", error=f"{type(error).__name__}: {error}")
        traceback.print_exc()
    finally:
        manifest["wall_seconds"] = time.monotonic() - start
        manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
        write_json(output / "manifest.json", manifest)
    return 0 if manifest["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
