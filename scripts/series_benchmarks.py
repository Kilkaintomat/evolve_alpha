#!/usr/bin/env python
"""Бенчмарки серии Э-3: RUONIA и IMOEX (полная доходность, mcftrr) по окнам.

Бенчмарки не зависят от эксперимента, считаются один раз: карты (PnL, Sharpe над
RUONIA, Calmar, MDD, CAGR) на окнах TRAIN / VAL / FULL (research) и, после вскрытия
холдаута, TEST и FULL+TEST (OOS-окно комбайнеров v2). Дневные ряды сохраняются для
графиков.

    PYTHONPATH=src .venv/bin/python scripts/series_benchmarks.py [--with-test]

Выход: experiments/comparison_e3/benchmarks.json + benchmarks_daily.csv.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402


def card(returns: pd.Series, *, deterministic_rate: bool = False) -> dict:
    """Сырые метрики без вычета RUONIA (правило 07-30). Для самой RUONIA Sharpe
    не считается: детерминированная ставка даёт неинформативный raw-Sharpe."""
    r = returns.dropna()
    if len(r) < 5:
        return {}
    path = (1.0 + r).cumprod().values
    peak = np.maximum.accumulate(path)
    mdd = float((1.0 - path / peak).max())
    rv = r.values
    sd = rv.std(ddof=1)
    years = len(r) / 252.0
    cagr = float(path[-1] ** (1.0 / max(years, 1e-9)) - 1.0)
    sharpe = float("nan") if deterministic_rate or sd <= 1e-14 \
        else float(rv.mean() / sd * np.sqrt(252))
    return {"net_pnl": float(path[-1] - 1.0),
            "sharpe": sharpe,
            "calmar": float(cagr / mdd) if mdd > 1e-12 else float("nan"),
            "max_drawdown": mdd, "cagr": cagr, "days": int(len(r))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-test", action="store_true",
                    help="включить окна с отложенной выборкой (нужен вскрытый холдаут)")
    ap.add_argument("--out", default="experiments/comparison_e3")
    args = ap.parse_args()

    if args.with_test:
        os.environ["ALPHA_PARTITION"] = "test"
    from foundation.panel_loader import load_panel, load_benchmark
    from foundation.market_series import ruonia_daily_rate
    from foundation.splits import SIM_START, TRAIN_END, GATE_START, GATE_END, TEST_START

    part = "train_val_test" if args.with_test else "train_val"
    panel = load_panel(part, include_warmup=True)
    ruonia = ruonia_daily_rate(panel)
    mcftrr = load_benchmark(part)
    imoex_ret = mcftrr.sort_index().pct_change(fill_method=None)

    windows = {"train": (SIM_START, TRAIN_END), "val": (GATE_START, GATE_END),
               "full": (SIM_START, GATE_END)}
    if args.with_test:
        windows["test"] = (TEST_START, None)
        windows["full_test"] = (SIM_START, None)

    out: dict = {"windows": {}, "partition": part}
    for name, (start, stop) in windows.items():
        sl = slice(start, stop)
        out["windows"][name] = {
            "span": f"{start:%Y-%m-%d}..{'end' if stop is None else f'{stop:%Y-%m-%d}'}",
            "imoex": card(imoex_ret.loc[sl]),
            "ruonia": card(ruonia.loc[sl], deterministic_rate=True)}
        b = out["windows"][name]
        print(f"{name:9s} IMOEX pnl={b['imoex'].get('net_pnl', float('nan')):+.1%} "
              f"sharpe={b['imoex'].get('sharpe', float('nan')):+.2f} "
              f"mdd={b['imoex'].get('max_drawdown', float('nan')):.1%} | "
              f"RUONIA pnl={b['ruonia'].get('net_pnl', float('nan')):+.1%}")

    out_dir = ROOT / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    # дневные ряды для графиков: доходности и уровни с нормировкой на 1 в начале ряда
    daily = pd.DataFrame({"imoex_ret": imoex_ret, "ruonia_ret": ruonia}).dropna(how="all")
    daily["imoex_equity"] = (1.0 + daily["imoex_ret"].fillna(0.0)).cumprod()
    daily["ruonia_equity"] = (1.0 + daily["ruonia_ret"].fillna(0.0)).cumprod()
    daily.to_csv(out_dir / "benchmarks_daily.csv")

    prev_p = out_dir / "benchmarks.json"
    if prev_p.is_file():
        # не терять уже посчитанные окна (напр., train/val/full до вскрытия)
        prev = json.loads(prev_p.read_text())
        prev.get("windows", {}).update(out["windows"])
        out["windows"] = prev["windows"] | out["windows"]
    prev_p.write_text(json.dumps(out, indent=2, ensure_ascii=False, default=float))
    print(f"написано {prev_p} и benchmarks_daily.csv")


if __name__ == "__main__":
    main()
