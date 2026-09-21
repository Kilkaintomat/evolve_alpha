#!/usr/bin/env python
"""Контур кросс-валидации: та же ось метрик, что и на полном фите, другая библиотека.

Отличие от fullfit_compare ровно одно — откуда взялась библиотека:

  контур A   эволюция видела 2013-2022 целиком, стат-тесты стадии 2 стоят на
             2023-2024, то есть там же, где потом читаются метрики;
  контур B   из 2014-2022 вырезано девять окон по десять недель, эволюция их не
             видела, стат-тесты стадии 2 стоят на этих окнах (exp_905).

Дальше всё одинаково: веса комбайнера считаются один раз на 2013-2022 целиком,
метрики читаются на 2023-2024, книга B2 три имени на ногу, две замены, 3 бп.
Тест 2025-2026 не открывается.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/cvfit_compare.py
    PYTHONPATH=src .venv/bin/python scripts/cvfit_compare.py --sets pool448 lib131
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fullfit_compare as ff  # noqa: E402  общий движок наборов и книги

EXP905 = ROOT / "experiments" / "exp_905"
W905 = EXP905 / "cutout_wf" / "wides"
OUT = ROOT / "experiments" / "cvfit_compare"

FIT_START, FIT_END = ff.FIT_START, ff.FIT_END
EVAL_START, EVAL_END = ff.EVAL_START, ff.EVAL_END


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="контур кросс-валидации: наборы признаков")
    ap.add_argument("--sets", nargs="+", default=None)
    ap.add_argument("--top-k", type=int, default=ff.TOP_K)
    ap.add_argument("--n-drop", type=int, default=ff.N_DROP)
    ap.add_argument("--fee-bps", type=float, default=ff.FEE_BPS)
    ap.add_argument("--top-n", type=int, default=32)
    ap.add_argument("--clusters", type=int, default=32)
    args = ap.parse_args(argv)

    # движок пишет ряды и отчёт в свой OUT, паспорт даёт константы книги
    ff.OUT = OUT
    ff.PASSPORT = EXP905 / "run_meta.json"
    ff.bootstrap()

    import pandas as pd
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel

    panel = load_panel("train_val")
    ret = panel["ret"].unstack("secid")
    dates = ret.index
    secids = list(ret.columns)
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    skip = EVAL_PROTOCOL.boundary_skip_bars

    fit_lo, fit_hi = pd.Timestamp(FIT_START), pd.Timestamp(FIT_END)
    ev_lo, ev_hi = pd.Timestamp(EVAL_START), pd.Timestamp(EVAL_END)
    fit_mask = (dates >= fit_lo) & (dates <= fit_hi)
    eval_mask = (dates >= ev_lo) & (dates <= ev_hi)
    fit_dates = trim_window_tail(dates[fit_mask])
    fwd_fit = target.loc[fit_dates].shift(-skip)

    ctx = {"panel": panel, "dates": dates, "secids": secids,
           "fwd": target.shift(-skip), "fit_mask": fit_mask, "eval_mask": eval_mask,
           "eval_lo": ev_lo, "eval_hi": ev_hi}

    print(f"панель {dates.min().date()}..{dates.max().date()}, {len(dates)} баров")
    print(f"обучение {fit_lo.date()}..{fit_hi.date()} ({int(fit_mask.sum())} баров), "
          f"метрики {ev_lo.date()}..{ev_hi.date()} ({int(eval_mask.sum())} баров)")
    print(f"книга B2: top_k={args.top_k} n_drop={args.n_drop} "
          f"комиссия {args.fee_bps:g} бп\n")

    lib = ff.admitted(EXP905 / "stage2_report.json")
    sets = {"pool448": (ff.all_ids(ff.W448), ff.W448),
            "lib131": (lib, W905)}

    # топ-32 исходного пула: те же критерии, что на контуре A
    q448 = ff.factor_quality(sets["pool448"][0], ff.W448, fit_dates, fwd_fit, target.columns)
    ids448, corr448 = ff.corr_matrix(sets["pool448"][0], ff.W448, fit_dates)
    pos448 = {f: i for i, f in enumerate(ids448)}
    structure = {"pool448_all": ff.set_structure(corr448, pos448, ids448)}
    for crit in ("abs_ic_last2y", "abs_icir"):
        pick = ff.order_by(q448[crit])[:args.top_n]
        name = f"pool448_top{args.top_n}_{crit}"
        sets[name] = (pick, ff.W448)
        structure[name] = ff.set_structure(corr448, pos448, pick)
        print(f"  топ-{args.top_n} пула 448 по {crit}: effective rank "
              f"{structure[name]['effective_rank']:.2f}", flush=True)

    # кластеры библиотеки контура B: геометрия |corr| через вложение, из кластера
    # берётся лучший по |ICIR| обучения — определения совпадают с контуром A
    order_lib = ff.rank_by_icir(lib, W905, fit_dates, fwd_fit, target.columns)
    ids_lib, corr_lib = ff.corr_matrix(lib, W905, fit_dates)
    pos_lib = {f: i for i, f in enumerate(ids_lib)}
    structure["lib131_all"] = ff.set_structure(corr_lib, pos_lib, ids_lib)
    pick = ff.kmeans_pick(ids_lib, corr_lib, order_lib, args.clusters, kind="embedding")
    sets[f"clusters{args.clusters}"] = (pick, W905)
    structure[f"clusters{args.clusters}"] = ff.set_structure(corr_lib, pos_lib, pick)
    print(f"  k средних на библиотеке 131: {args.clusters} кластеров, "
          f"effective rank {structure[f'clusters{args.clusters}']['effective_rank']:.2f}\n",
          flush=True)

    names = args.sets or list(sets)
    report = {"contour": "cv_cutout_windows", "library": "exp_905",
              "fit": [FIT_START, FIT_END], "eval": [EVAL_START, EVAL_END],
              "book": {"top_k": args.top_k, "n_drop": args.n_drop,
                       "fee_bps": args.fee_bps, "kind": "B2 beta-neutral"},
              "eval_protocol": EVAL_PROTOCOL.fingerprint(), "sets": {}}
    for name in names:
        if name not in sets:
            print(f"  пропуск: набор {name!r} не определён")
            continue
        fids, cache = sets[name]
        print(f"  {name}: {len(fids)} факторов", flush=True)
        t0 = time.time()
        report["sets"][name] = ff.run_set(name, fids, cache, ctx, args)
        report["sets"][name]["seconds"] = round(time.time() - t0, 1)

    report["benchmarks"] = ff.benchmarks(ctx)
    report["structure"] = structure
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"\nwrote {(OUT / 'report.json').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
