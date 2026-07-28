#!/usr/bin/env python
"""Э-1: выбор бенчмарка для очистки от беты (без LLM).

П-3 включает бета-резидуал вместо превышения над ставкой RUONIA, а какой ряд считать
рынком, решает этот эксперимент. Сравниваются два провайдера:

  imoex         индекс МосБиржи, ценовой, взвешенный по капитализации;
  synthetic_ew  равновзвешенное среднее по вселенной, ближе к общему фактору наших имён,
                и книга у нас тоже равновзвешенная.

Третьего варианта нет: ruonia_excess по П-3 тождественно равен работе без очистки
(вычитание одной величины у всех бумаг дня ранги не меняет).

Меряется перенос: для каждого фактора пула считается средний RankIC на окне оценивания и
на следующем окне, затем по всем факторам берётся ранговая корреляция между этими двумя
величинами. Берётся цель с большим переносом; уровень IC приводится рядом как контроль.

Оба окна лежат ВНУТРИ окна обучения (по умолчанию 2014-2019 и 2020-2022): выбор
бенчмарка это выбор, а по ограничению 3 одно окно обслуживает один выбор, поэтому окно
допуска на него не тратится.

Запуск (долгий, в tmux):
    PYTHONPATH=src .venv/bin/python scripts/exp_benchmark_choice.py --pool alpha_448
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))   # сиды резолвят `from helper import *`

from foundation.panel_loader import load_panel                      # noqa: E402
from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail  # noqa: E402
from foundation.market_series import market_return                  # noqa: E402
from foundation.splits import SIM_START, TRAIN_END                   # noqa: E402
from foundation.universe import apply_universe                       # noqa: E402
from factor_research.ic_metrics import residualize_returns, ic_series  # noqa: E402

PROVIDERS = ("imoex", "synthetic_ew")
OUT = ROOT / "docs" / "protocol" / "e1_benchmark_choice.json"


def _entrypoint(path: Path):
    spec = importlib.util.spec_from_file_location(f"seed_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def _targets(panel: pd.DataFrame, ret: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Цель предсказания под каждым бенчмарком: бета-резидуал по индивидуальной бете."""
    out = {}
    for provider in PROVIDERS:
        mkt = market_return(panel, provider=provider)
        resid = residualize_returns(ret, mkt, window_bars=EVAL_PROTOCOL.beta_window_bars)
        out[provider] = resid.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default="alpha_448")
    ap.add_argument("--split", default="2019-12-31",
                    help="граница между окном оценивания и окном проверки внутри окна обучения")
    ap.add_argument("--limit", type=int, default=0, help="ограничить число факторов (отладка)")
    args = ap.parse_args()

    panel = load_panel("train_val", include_warmup=True)
    panel = panel[panel.index.get_level_values("begin") <= TRAIN_END]
    ret = panel["ret"].unstack("secid")
    split = pd.Timestamp(args.split)

    dates_a = trim_window_tail(ret.index[(ret.index >= SIM_START) & (ret.index <= split)])
    dates_b = trim_window_tail(ret.index[(ret.index > split) & (ret.index <= TRAIN_END)])
    print(f"окно оценивания {dates_a[0]:%Y-%m-%d}..{dates_a[-1]:%Y-%m-%d} ({len(dates_a)} баров), "
          f"окно проверки {dates_b[0]:%Y-%m-%d}..{dates_b[-1]:%Y-%m-%d} ({len(dates_b)} баров)")

    targets = _targets(panel, ret)
    files = sorted((ROOT / "src" / "seed_pools" / args.pool).glob("seed_*.py"))
    if args.limit:
        files = files[:args.limit]
    print(f"пул {args.pool}: {len(files)} факторов, провайдеры {PROVIDERS}")

    rows: list[dict] = []
    t0 = time.time()
    for i, path in enumerate(files, 1):
        try:
            F = _entrypoint(path)(panel)
            F = F.unstack("secid") if isinstance(F, pd.Series) else F
            F = apply_universe(F.astype(float).reindex(columns=ret.columns), panel)
        except Exception as exc:  # noqa: BLE001 - сид может быть неприменим к панели
            continue
        rec = {"seed": path.stem}
        ok = True
        for provider, fwd in targets.items():
            ic_a = ic_series(F.reindex(dates_a), fwd.reindex(dates_a), method="spearman")
            ic_b = ic_series(F.reindex(dates_b), fwd.reindex(dates_b), method="spearman")
            if len(ic_a) < 100 or len(ic_b) < 60:
                ok = False
                break
            rec[f"{provider}_a"] = float(ic_a.mean())
            rec[f"{provider}_b"] = float(ic_b.mean())
            sd = float(ic_a.std())
            rec[f"{provider}_icir_a"] = float(ic_a.mean() / sd) if sd > 1e-12 else 0.0
        if ok:
            rows.append(rec)
        if i % 50 == 0:
            print(f"  {i}/{len(files)} факторов, {time.time() - t0:.0f} c, годных {len(rows)}")

    df = pd.DataFrame(rows).dropna()
    print(f"\nсчитано на {len(df)} факторах")
    result = {"pool": args.pool, "n_factors": int(len(df)),
              "window_a": [str(dates_a[0].date()), str(dates_a[-1].date())],
              "window_b": [str(dates_b[0].date()), str(dates_b[-1].date())],
              "providers": {}}
    for provider in PROVIDERS:
        a, b = df[f"{provider}_a"].to_numpy(), df[f"{provider}_b"].to_numpy()
        rho, pval = stats.spearmanr(a, b)
        result["providers"][provider] = {
            "transfer_spearman": float(rho), "transfer_pvalue": float(pval),
            "mean_abs_ic_a": float(np.mean(np.abs(a))),
            "mean_abs_ic_b": float(np.mean(np.abs(b))),
            "mean_icir_a": float(df[f"{provider}_icir_a"].mean()),
        }
        print(f"{provider:14s} перенос rho={rho:+.3f} (p={pval:.1e}), "
              f"|IC| окно A {np.mean(np.abs(a)):.4f} -> окно B {np.mean(np.abs(b)):.4f}")

    winner = max(PROVIDERS, key=lambda p: result["providers"][p]["transfer_spearman"])
    result["winner"] = winner
    delta = (result["providers"][winner]["transfer_spearman"]
             - min(result["providers"][p]["transfer_spearman"] for p in PROVIDERS))
    result["margin"] = float(delta)
    print(f"\nвыбран бенчмарк: {winner} (преимущество по переносу {delta:+.3f})")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"записано в {OUT}")


if __name__ == "__main__":
    main()
