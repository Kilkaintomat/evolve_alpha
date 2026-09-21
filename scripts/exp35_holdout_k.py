#!/usr/bin/env python
"""exp35 — кривая по K на отложенном окне 2025-01-01..2026-07-31.

Вопрос: насколько можно сузить библиотеку exp_22 (347 факторов) и что при этом
происходит с качеством — на окне, которого не было в exp33.

Что считается. Композит `equal_rank` (П-21: центрированный pct-rank, равные модули
1/K, знак с окна обучения 2014-2022) для наборов трёх видов:
  * `full`     — вся библиотека, 347;
  * `random-K` — 499 случайных наборов на каждое K, перестановки те же, что в exp33;
  * `icir/sharpe/calmar-K` — top-K по величине, посчитанной ТОЛЬКО на окне обучения.
Для K=1 вместо случайных выборок берутся все 347 факторов по одному: это полное
распределение, а не его выборка.

Первичная величина — средний дневной RankIC (П-17: решение выносится по RankIC,
книжные метрики контрольные). Книга здесь не считается совсем.

СТАТУС ОКНА. 2025+ вскрывалось раньше (флаги `UNLOCKED_ONCE.flag` в exp_22…exp_27),
поэтому результат описательный, а не свидетельский. Отбор факторов при этом на окно
не смотрел: библиотека, знаки и порядки селекторов взяты с 2014-2024 без изменений.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/exp35_holdout_k.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import exp33_feature_sets as fs          # noqa: E402  библиотека, перестановки, селекторы
import exp33_run as e33                  # noqa: E402  bootstrap и знаки FIT

OUT = ROOT / "experiments" / "exp35_holdout_k"
TEST_START, TEST_END = "2025-01-01", "2026-07-31"
K_LEVELS = [260, 173, 100, 50, 30, 15, 5]   # сетка exp33; 347 идёт как full, 1 — как все одиночные
N_SEEDS = 499
SELECTORS = ["icir", "sharpe", "calmar"]
MIN_NAMES = 6                            # порог exp_stats.daily_rankic


def _rank_pct_centered(wide, dates, columns):
    """Центрированный pct-rank фактора на тестовых барах; пропуск даёт нулевой вклад."""
    import pandas as pd

    r = wide.rank(axis=1, pct=True)
    r = r.reindex(index=dates, columns=columns)
    centered = r.sub(r.mean(axis=1), axis=0)
    return centered.to_numpy(dtype=float)


def _prepare_target(fwd, dates, columns):
    """Ранги форвардного таргета и нормировка — считаются один раз на все атомы.

    Композит после fillna(0) не содержит NaN, поэтому пара «скор-таргет» в
    exp_stats.daily_rankic отбрасывается исключительно по таргету: маска общая.
    """
    from scipy.stats import rankdata

    y = fwd.reindex(index=dates, columns=columns).to_numpy(dtype=float)
    yr = rankdata(y, axis=1, nan_policy="omit")
    mask = ~np.isnan(yr)
    ok = mask.sum(axis=1) >= MIN_NAMES
    yc = yr - np.nanmean(np.where(mask, yr, np.nan), axis=1, keepdims=True)
    yc = np.where(mask, yc, 0.0)
    ynorm = np.sqrt((yc ** 2).sum(axis=1))
    return mask, ok, yc, ynorm


def _mean_rankic(comp, mask, ok, yc, ynorm):
    """Средний дневной Spearman композита против таргета, вектор по барам."""
    from scipy.stats import rankdata

    s = np.where(mask, comp, np.nan)
    sr = rankdata(s, axis=1, nan_policy="omit")
    sc = sr - np.nanmean(np.where(mask, sr, np.nan), axis=1, keepdims=True)
    sc = np.where(mask, sc, 0.0)
    snorm = np.sqrt((sc ** 2).sum(axis=1))
    denom = snorm * ynorm
    rho = np.divide((sc * yc).sum(axis=1), denom, out=np.full(len(comp), np.nan),
                    where=(denom > 0) & ok)
    return rho


def main() -> int:
    t0 = time.time()
    e33.bootstrap()
    os.environ["ALPHA_PARTITION"] = "test"      # ТОЛЬКО чтение; отбор окна не касается

    import pandas as pd
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel

    panel = load_panel("train_val_test")
    ret = panel["ret"].unstack("secid")
    dates = ret.index
    print(f"панель: {dates.min().date()}..{dates.max().date()}, {len(dates)} баров", flush=True)

    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    fwd = target.shift(-EVAL_PROTOCOL.boundary_skip_bars)

    fit_dates = trim_window_tail(dates[(dates >= fs.FIT_START) & (dates <= fs.FIT_END)])
    test_dates = trim_window_tail(dates[(dates >= TEST_START) & (dates <= TEST_END)])
    print(f"FIT {len(fit_dates)} баров, TEST {test_dates.min().date()}.."
          f"{test_dates.max().date()} — {len(test_dates)} баров", flush=True)

    fids = fs.library_fids()
    wides = {}
    for fid in fids:
        w = pd.read_parquet(fs.WIDES_SRC / f"{fid}.parquet")
        w.index = pd.DatetimeIndex(w.index)
        w.index.name, w.columns.name = "begin", "secid"
        wides[fid] = w
    columns = wides[fids[0]].columns
    print(f"вайды: {len(fids)} факторов, {len(columns)} имён", flush=True)

    fwd_fit = target.loc[fit_dates].shift(-EVAL_PROTOCOL.boundary_skip_bars)
    signs, sign_source = e33._fit_signs(wides, fwd_fit, fit_dates, fids)
    print(f"знаки FIT: {len(signs)}, источники {pd.Series(sign_source).value_counts().to_dict()}",
          flush=True)

    # R[i] — вклад одного фактора со знаком; сумма по набору, делённая на K, и есть композит
    R = np.stack([np.nan_to_num(_rank_pct_centered(wides[f], test_dates, columns), nan=0.0)
                  * signs[f] for f in fids])
    print(f"матрица вкладов {R.shape}, {R.nbytes / 1e6:.0f} МБ", flush=True)

    mask, ok, yc, ynorm = _prepare_target(fwd, test_dates, columns)
    print(f"баров с >= {MIN_NAMES} именами: {int(ok.sum())} из {len(ok)}", flush=True)

    pos = {f: i for i, f in enumerate(fids)}

    def composite(members):
        comp = np.zeros(R.shape[1:], dtype=float)
        for f in members:
            comp += R[pos[f]]
        return comp / len(members)

    def atom(rule, k, members, seed=None):
        rho = _mean_rankic(composite(members), mask, ok, yc, ynorm)
        return {"set_id": fs.set_id(rule, k, seed), "rule": rule, "K": k,
                "seed": "" if seed is None else seed,
                "mean_rankic": float(np.nanmean(rho)),
                "rankic_ir": float(np.nanmean(rho) / np.nanstd(rho, ddof=1)),
                "pos_rankic_days": float(np.nanmean(rho > 0)),
                "n_bars_rankic": int(np.isfinite(rho).sum())}

    rows = [atom("full", len(fids), fids)]
    print(f"full K=347: RankIC {rows[0]['mean_rankic']:.6f}", flush=True)

    stats = fs.read_factor_stats()
    for rule in SELECTORS:
        order = fs.selector_order(stats, rule)
        for k in K_LEVELS + [1]:
            rows.append(atom(rule, k, fs.selected_set(order, k)))

    for k in K_LEVELS:
        for seed in range(N_SEEDS):
            perm = fs.permutation(seed, len(fids))
            rows.append(atom("random", k, fs.random_set(fids, perm, k), seed=seed))
        done = [r for r in rows if r["rule"] == "random" and r["K"] == k]
        med = np.median([r["mean_rankic"] for r in done])
        print(f"random K={k}: {len(done)} наборов, медиана RankIC {med:.6f} "
              f"[{time.time() - t0:.0f} c]", flush=True)

    # K=1 — все 347 факторов по одному, полное распределение вместо выборки
    for i, f in enumerate(fids):
        rows.append(atom("single", 1, [f], seed=i))
    print(f"single K=1: 347 факторов, медиана "
          f"{np.median([r['mean_rankic'] for r in rows if r['rule'] == 'single']):.6f}", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "atoms.csv", index=False)

    meta = {"window": [str(test_dates.min().date()), str(test_dates.max().date())],
            "n_bars": int(len(test_dates)), "n_bars_scored": int(ok.sum()),
            "library_fingerprint": fs.library_fingerprint(fids),
            "eval_protocol": EVAL_PROTOCOL.fingerprint(),
            "panel_dir": os.environ.get("ALPHA_PANEL_DIR"),
            "n_seeds": N_SEEDS, "k_levels": K_LEVELS,
            "window_status": "вскрыто ранее (UNLOCKED_ONCE в exp_22..exp_27); статус описательный",
            "seconds": round(time.time() - t0, 1)}
    (OUT / "run_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"готово за {meta['seconds']} c -> {OUT.relative_to(ROOT)}/atoms.csv", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
