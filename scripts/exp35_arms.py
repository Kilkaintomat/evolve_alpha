#!/usr/bin/env python
"""exp35b — все армы на сетке K, окно 2025-01-03..2026-07-29.

Сетка K та же, что в exp33: 347, 260, 173, 100, 50, 30, 15, 5 (плюс 1 там, где
модель не нужна). Правило отбора — `icir`: для него обученные модели уже лежат в
exp33 (`z3_grid/models`, `z1_control/models`), поэтому переобучение не требуется —
модели фитились на 2014-2022 и здесь только применяются к новым барам.

`equal_rank` считается напрямую: обученных параметров у него нет.

Выход: `arms_icir.csv` — строка на (арм, K) со средним дневным RankIC и книжными
метриками B2. Первичная величина — RankIC (П-17), книга контрольная.
"""
from __future__ import annotations

import json
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import exp33_feature_sets as fs          # noqa: E402
import exp33_run as e33                  # noqa: E402
import exp35_holdout_k as x35            # noqa: E402

OUT = ROOT / "experiments" / "exp35_holdout_k"
K_GRID = [347, 260, 173, 100, 50, 30, 15, 5]
RULE = "icir"
Z3 = ROOT / "experiments" / "exp33_feature_pruning" / "z3_grid" / "models"
Z1 = ROOT / "experiments" / "exp33_feature_pruning" / "z1_control" / "models"


def _model_path(arm: str, k: int) -> Path:
    return (Z1 if k == fs.K_FULL else Z3) / f"{arm}__{fs.set_id('full' if k == fs.K_FULL else RULE, k)}.pkl"


def main() -> int:
    t0 = time.time()
    e33.bootstrap()
    os.environ["ALPHA_PARTITION"] = "test"

    import pandas as pd
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel
    from factor_portfolio.beta_neutral import simulate_beta_neutral

    panel = load_panel("train_val_test")
    ret = panel["ret"].unstack("secid")
    dates = ret.index
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    fwd = target.shift(-EVAL_PROTOCOL.boundary_skip_bars)
    fit_dates = trim_window_tail(dates[(dates >= fs.FIT_START) & (dates <= fs.FIT_END)])
    book_dates = dates[(dates >= x35.TEST_START) & (dates <= x35.TEST_END)]
    test_dates = trim_window_tail(book_dates)

    fids = fs.library_fids()
    wides = {}
    for fid in fids:
        w = pd.read_parquet(fs.WIDES_SRC / f"{fid}.parquet")
        w.index = pd.DatetimeIndex(w.index)
        w.index.name, w.columns.name = "begin", "secid"
        wides[fid] = w
    columns = wides[fids[0]].columns
    fwd_fit = target.loc[fit_dates].shift(-EVAL_PROTOCOL.boundary_skip_bars)
    signs, _ = e33._fit_signs(wides, fwd_fit, fit_dates, fids)
    print(f"TEST {test_dates.min().date()}..{test_dates.max().date()}, {len(test_dates)} баров; "
          f"вайды {len(fids)}", flush=True)

    R = np.stack([np.nan_to_num(x35._rank_pct_centered(wides[f], test_dates, columns), nan=0.0)
                  * signs[f] for f in fids])
    pos = {f: i for i, f in enumerate(fids)}
    mask, ok, yc, ynorm = x35._prepare_target(fwd, test_dates, columns)

    order = fs.selector_order(fs.read_factor_stats(), RULE)
    arms = json.loads((fs.OUT / "arms.json").read_text())["arms"]
    learned = [a for a in arms if a != "equal_rank"]
    print(f"армы: equal_rank (без модели) + {len(learned)} обучаемых", flush=True)

    # длинная матрица только на тестовых барах: 398 x 76 строк, колонки по требованию
    x_test = pd.DataFrame({fid: wides[fid].reindex(index=test_dates, columns=columns)
                           .stack(future_stack=True) for fid in fids})

    def book(comp_df):
        res = simulate_beta_neutral(comp_df, panel, sim_start=str(book_dates.min().date()),
                                    sim_stop=str(book_dates.max().date()),
                                    top_k=fs.TOP_K, n_drop=fs.N_DROP)
        m = res.metrics
        return {"net_pnl": float(m["net_pnl"]), "sharpe": float(m["sharpe"]),
                "max_drawdown": float(m["max_drawdown"])}

    rows = []
    for k in K_GRID + [1]:
        members = fids if k == fs.K_FULL else fs.selected_set(order, k)
        # equal_rank — прямой расчёт
        comp = np.zeros(R.shape[1:])
        for f in members:
            comp += R[pos[f]]
        comp /= len(members)
        rho = x35._mean_rankic(comp, mask, ok, yc, ynorm)
        row = {"arm": "equal_rank", "rule": RULE, "K": k, "source": "прямой расчёт",
               "mean_rankic": float(np.nanmean(rho))}
        row.update(book(pd.DataFrame(comp, index=test_dates, columns=columns)))
        rows.append(row)

        if k == 1:
            print(f"K=1: только equal_rank (обученных моделей на одну фичу нет)", flush=True)
            continue
        for arm in learned:
            mp = _model_path(arm, k)
            if not mp.is_file():
                rows.append({"arm": arm, "rule": RULE, "K": k, "source": "нет модели",
                             "mean_rankic": np.nan, "net_pnl": np.nan, "sharpe": np.nan,
                             "max_drawdown": np.nan})
                continue
            cmb = pickle.loads(mp.read_bytes())
            scores = cmb.predict(x_test[members])
            scores.index.names = ["begin", "secid"]
            wide = scores.unstack("secid").reindex(index=test_dates, columns=columns)
            arr = np.nan_to_num(wide.to_numpy(dtype=float), nan=0.0)
            rho = x35._mean_rankic(arr, mask, ok, yc, ynorm)
            r = {"arm": arm, "rule": RULE, "K": k, "source": mp.parent.parent.name,
                 "mean_rankic": float(np.nanmean(rho))}
            r.update(book(pd.DataFrame(arr, index=test_dates, columns=columns)))
            rows.append(r)
        got = [r for r in rows if r["K"] == k]
        print(f"K={k}: {len(got)} армов, лучший RankIC "
              f"{max(r['mean_rankic'] for r in got if r['mean_rankic'] == r['mean_rankic']):.5f} "
              f"[{time.time() - t0:.0f} c]", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / "arms_icir.csv", index=False)
    print(f"готово за {time.time() - t0:.0f} c -> {(OUT / 'arms_icir.csv').relative_to(ROOT)}",
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
