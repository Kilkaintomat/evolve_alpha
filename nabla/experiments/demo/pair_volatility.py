"""Run and replay a paired baseline and one predeclared entry filter."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MAX_ENTRY_VOL_BPS = 20
CONF = ROOT / "experiments/demo/target-weights.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_comparable(baseline, filtered):
    for field in ("bars_sha256", "engine_sha256", "versions", "candidate_sha256", "evaluator"):
        if baseline[field] != filtered[field]:
            raise ValueError(f"Different {field} across runs")
    config = deepcopy(filtered["config"])
    if (config["parameters"].pop("max_entry_vol_bps", None) != MAX_ENTRY_VOL_BPS
            or config != baseline["config"]):
        raise ValueError("Only the entry volatility threshold may differ across runs")


def run_pair(output, nhf_root):
    output.mkdir(parents=True, exist_ok=False)
    bars = output / "bars.parquet"
    prepare = [sys.executable, str(ROOT / "experiments/demo/prepare_target_bars.py"), "--output", str(bars)]
    if nhf_root:
        prepare.extend(["--nhf-root", str(nhf_root)])
    subprocess.run(prepare, check=True)
    command = [sys.executable, str(ROOT / "scripts/af.py"), "target-weights"]
    baseline_config = read(CONF)
    for name in ("baseline", "filtered"):
        config = deepcopy(baseline_config)
        if name == "filtered":
            config["parameters"]["max_entry_vol_bps"] = MAX_ENTRY_VOL_BPS
        config_path = output / f"{name}.json"
        write(config_path, config)
        bundle = output / f"{name}-signals"
        subprocess.run(command + ["generate", "--bars", str(bars), "--config", str(config_path),
                                  "--output", str(bundle)], check=True)
        evaluate = command + ["evaluate", "--bars", str(bars), "--bundle", str(bundle)]
        run = output / name
        replay = output / f"{name}-replay"
        for path in (run, replay):
            subprocess.run(evaluate + ["--output", str(path)], check=True)
    summarize(output, bars)


def summarize(output, bars):
    """Compare the two finished runs and their independent replays."""
    metrics, entries, manifests = {}, {}, {}
    baseline_config = read(CONF)
    for name in ("baseline", "filtered"):
        run = output / name
        replay = output / f"{name}-replay"
        bundle = output / f"{name}-signals"
        manifests[name] = read(bundle / "manifest.json")
        evaluated = read(run / "manifest.json")
        if evaluated["status"] != "complete" or manifests[name]["status"] != "complete":
            raise ValueError(f"{name}: incomplete run")
        for field in ("bars_sha256", "engine_sha256", "evaluator", "versions", "config"):
            if evaluated[field] != manifests[name][field]:
                raise ValueError(f"{name}: different {field} at evaluation")
        if evaluated["signal_manifest_sha256"] != file_digest(bundle / "manifest.json"):
            raise ValueError(f"{name}: evaluation used a different signal bundle")
        if manifests[name]["signals_sha256"] != file_digest(bundle / "signals.parquet"):
            raise ValueError(f"{name}: signals changed after generation")
        if file_digest(bundle / "candidate.py") != manifests[name]["candidate_sha256"]:
            raise ValueError(f"{name}: candidate changed after generation")
        for filename, digest in evaluated["artifacts"].items():
            if any(file_digest(directory / filename) != digest
                   for directory in (run, replay)):
                raise ValueError(f"{name}: changed artifact {filename}")
        if evaluated != read(replay / "manifest.json"):
            raise ValueError(f"{name}: replay differs from original evaluation")
        signals = pd.read_parquet(bundle / "signals.parquet")
        entries[name] = signals.loc[(signals.symbol == "CHMF") & (signals.weight != 0),
                                    ["decision_at", "weight"]]
        fills = pd.read_parquet(run / "fills.parquet")
        perf = read(run / "performance.json")
        metrics[name] = {"entries": len(entries[name]), "fills": perf["fills"],
                         "turnover_rub": float((fills.shares.abs() * fills.price).sum()),
                         "fees": perf["fees"], "net_pnl": perf["net_pnl"],
                         "max_drawdown_pct": perf["max_drawdown_pct"]}
    if manifests["baseline"]["config"] != baseline_config:
        raise ValueError("Unexpected baseline configuration")
    check_comparable(manifests["baseline"], manifests["filtered"])
    if file_digest(bars) != manifests["baseline"]["bars_sha256"]:
        raise ValueError("Market data changed before entry audit")
    audit = entries["baseline"].merge(entries["filtered"], on=["decision_at", "weight"],
                                      how="outer", indicator=True, validate="one_to_one")
    if audit["_merge"].eq("right_only").any():
        raise ValueError("Filtered variant introduced an entry outside the baseline")
    audit["blocked"] = audit.pop("_merge").eq("left_only")
    prices = pd.read_parquet(bars).pivot(index="bar_end", columns="symbol", values="close").dropna()
    ratio = np.log(prices.CHMF / prices.NLMK)
    source_path = ROOT / "strategies/target-weights/pair_reversion.py"
    if file_digest(source_path) != manifests["filtered"]["candidate_sha256"]:
        raise ValueError("Candidate changed before entry audit")
    volatility = runpy.run_path(str(source_path))["entry_volatility_bps"]
    vol_bps = volatility(ratio, baseline_config["parameters"]["lookback"])
    audit["vol_bps"] = audit.decision_at.map(vol_bps)
    if not audit.blocked.eq(~audit.vol_bps.le(MAX_ENTRY_VOL_BPS)).all():
        raise ValueError("Signal differences do not match the predeclared entry filter")
    missing_window = int(audit.vol_bps.isna().sum())
    above_threshold = int(audit.vol_bps.gt(MAX_ENTRY_VOL_BPS).sum())
    audit.to_csv(output / "entries.csv", index=False)
    source = read(output / "baseline/manifest.json")["market_source"]
    write(output / "comparison.json", {"market_source": source, "max_entry_vol_bps": MAX_ENTRY_VOL_BPS,
                                       "blocked_entries": int(audit.blocked.sum()),
                                       "missing_window": missing_window, "above_threshold": above_threshold,
                                       "runs": metrics})
    report = ["# CHMF–NLMK · фильтр волатильности при входе", "", source, "",
              "| Показатель | Baseline | Фильтр |", "|---|---:|---:|"]
    labels = {"entries": "Входы по сигналу", "fills": "Исполнения", "turnover_rub": "Оборот, ₽",
              "fees": "Комиссии, ₽", "net_pnl": "Чистый PnL, ₽", "max_drawdown_pct": "Макс. просадка, %"}
    for key, label in labels.items():
        precision = 0 if key in ("entries", "fills") else 4 if key == "max_drawdown_pct" else 2
        report.append(f"| {label} | {metrics['baseline'][key]:.{precision}f} | {metrics['filtered'][key]:.{precision}f} |")
    report.extend(["", f"Пропущено входов: {int(audit.blocked.sum())}. [Время и вес CHMF](entries.csv).",
                   f"Неполное окно: {missing_window}. Выше порога: {above_threshold}.",
                   "Шаг оценки — минута. Конечные позиции оценены по последнему close.",
                   "Оборот — сумма абсолютных стоимостей исполнений обеих ног. Прогон иллюстрирует механику.",
                   "[Baseline](baseline/report.md) · [Вариант](filtered/report.md) · [Числа](comparison.json)"])
    (output / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(output / "report.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="Study directory (must be new for a full run)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--summarize-bars", type=Path, help="Summarize existing runs and replays using this bars file")
    mode.add_argument("--nhf-root", type=Path, help="Use two local development sessions instead of the synthetic fixture")
    args = parser.parse_args()
    if args.summarize_bars:
        summarize(args.output.resolve(), args.summarize_bars.resolve())
    else:
        run_pair(args.output.resolve(), args.nhf_root)
