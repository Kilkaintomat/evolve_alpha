#!/usr/bin/env python
"""Walk-forward lightgbm в гонке комбайнеров B2 k=3/n_drop=2: арм lightgbm_wf.

Отличие от арма lightgbm (один фит на TRAIN 2014-2022): модель переобучается
каждые apply-bars баров с подбором гиперпараметров optuna на отдельном
валидационном отрезке, поэтому КАЖДЫЙ прогноз вневыборочный, включая окно fit.

Схема на каждом шаге walk-forward (дефолты: train 100 / val 100 / apply 30,
решение пользователя 2026-08-14; прежняя схема с внутренней валидацией из 20
баров того же окна переобучалась на шум и держала два убыточных года подряд):
  1. Отрезок обучения: train-bars баров, за ним отрезок подбора: val-bars
     баров, за ним блок применения apply-bars баров. Между обучением и
     подбором и между подбором и применением пурж skip баров (лаг таргета
     ic_skip+horizon), иначе таргеты хвоста заглядывают вперёд.
  2. Optuna (trials трейлов, TPE, сид = номер шага): каждый кандидат
     параметров обучается на отрезке обучения и оценивается средним дневным
     rank IC прогноза на отрезке подбора.
  3. Финальная модель с лучшими параметрами обучается на свежих val-bars
     барах (пуржёванных перед применением) и прогнозирует скоры на следующие
     apply-bars баров.
Склейка прогнозов даёт каузальный композит на всю панель; далее те же
5 окон и simulate_beta_neutral, что у остальных комбайнеров
(scripts/combiners_b2_k3n2.py). Recency-весов внутри короткого окна нет.

Выход в каталог гонки (b2_k3n2 или b2_k3n2_strong при --tag strong):
  composite_lightgbm_wf.parquet, lightgbm_wf__b2k3n2.json,
  daily_lightgbm_wf_<win>.csv. Отчёты собирают его как обычный комбайнер.

Запуск (долгий, только tmux):
  PYTHONPATH=src .venv/bin/python scripts/combiners_b2_k3n2_wf.py --exp 22
  PYTHONPATH=src .venv/bin/python scripts/combiners_b2_k3n2_wf.py --exp 22 \
      --factors experiments/exp_22/selected_strong --tag strong
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
COMB_ROOT = ROOT / "experiments" / "holdout26_combiners"
ARM = "lightgbm_wf"
WINDOW_DEFS: dict[str, tuple[str, str | None]] = {
    "fit": ("2014-01-01", "2022-12-31"),
    "val": ("2023-01-01", "2024-12-31"),
    "w202501": ("2025-01-01", None),
    "w202601": ("2026-01-01", None),
    "w202603": ("2026-03-01", None),
}
def _bootstrap_env(exp: int) -> dict:
    meta = json.loads(
        (ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    contract = meta.get("contract_dir")
    if contract and not Path(contract).is_dir():
        fallback = ROOT / "src" / "alpha_factors_run" / f"exp{exp}"
        contract = str(fallback) if fallback.is_dir() else None
    if contract:
        os.environ["ALPHA_HELPER_DIR"] = contract
    os.environ["ALPHA_PANEL_DIR"] = str(PANEL_DIR)
    os.environ["ALPHA_PARTITION"] = "test"
    return meta


def main() -> None:
    ap = argparse.ArgumentParser(
        description="walk-forward lightgbm (optuna) в гонке комбайнеров B2")
    ap.add_argument("--exp", type=int, default=22)
    ap.add_argument("--factors", default=None,
                    help="каталог факторов (дефолт experiments/exp_<N>/selected)")
    ap.add_argument("--tag", default="",
                    help="суффикс каталога гонки, например strong")
    ap.add_argument("--train-bars", type=int, default=100,
                    help="отрезок обучения кандидатов optuna, баров (до пуржа)")
    ap.add_argument("--val-bars", type=int, default=100,
                    help="отрезок подбора гиперпараметров, баров (до пуржа); "
                         "финальная модель обучается на нём же")
    ap.add_argument("--apply-bars", type=int, default=30,
                    help="блок применения, баров")
    ap.add_argument("--trials", type=int, default=20,
                    help="трейлов optuna на каждый перефит")
    ap.add_argument("--windows", default=",".join(WINDOW_DEFS))
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--n-drop", type=int, default=2)
    args = ap.parse_args()
    win_names = [w.strip() for w in args.windows.split(",") if w.strip()]

    _bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))
    helper_dir = os.environ.get("ALPHA_HELPER_DIR")
    if helper_dir:
        sys.path.insert(0, helper_dir)

    import numpy as np
    import optuna
    import pandas as pd
    import lightgbm as lgb
    import run_stage3 as s3
    from foundation.panel_loader import load_panel, load_benchmark
    from foundation.market_series import ruonia_daily_rate, ic_target
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.annualization import ANNUAL_BARS
    from foundation.scoring import calmar_from_path
    from foundation.holdout_lock import require_unlocked
    from factor_portfolio.topk_sim import _ulcer_index
    from factor_portfolio.beta_neutral import simulate_beta_neutral, FEE

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    require_unlocked(args.exp)

    set_name = f"exp_{args.exp}"
    suffix = f"_{args.tag}" if args.tag else ""
    out_dir = COMB_ROOT / f"b2_k{args.k}n{args.n_drop}{suffix}"
    out_dir.mkdir(parents=True, exist_ok=True)
    res_path = out_dir / f"{ARM}__b2k3n2.json"
    if res_path.is_file():
        print(f"{ARM}: уже посчитан ({res_path}), пропуск", flush=True)
        return
    print(f"{ARM}: книга B2 k={args.k} n_drop={args.n_drop}, "
          f"комиссия {FEE * 1e4:g} бп, train {args.train_bars} / "
          f"val {args.val_bars} / apply {args.apply_bars} / "
          f"trials {args.trials}", flush=True)

    panel = load_panel("train_val_test")
    begin_lv = panel.index.get_level_values("begin")
    bars = begin_lv.unique().sort_values()
    sim_stop = bars[-1]
    print(f"панель {PANEL_DIR.name}: {bars[0].date()}..{sim_stop.date()}, "
          f"{len(bars)} баров", flush=True)
    windows = {}
    for w in win_names:
        start, stop = WINDOW_DEFS[w]
        stop_ts = sim_stop if stop is None else min(pd.Timestamp(stop), sim_stop)
        windows[w] = (pd.Timestamp(start), stop_ts)

    # --- вайды из общего кэша гонки ------------------------------------------
    t0 = time.time()
    base = Path(args.factors) if args.factors else \
        ROOT / "experiments" / set_name / "selected"
    cache = COMB_ROOT / "wides" / set_name
    cache.mkdir(parents=True, exist_ok=True)
    recs = {d.name: d for d in sorted(base.iterdir())
            if d.is_dir() and (d / "factor.py").exists()}
    wides: dict[str, pd.DataFrame] = {}
    for i, (fid, d) in enumerate(recs.items(), 1):
        p = cache / f"{fid}.parquet"
        if p.is_file():
            w = pd.read_parquet(p)
            w.index = pd.DatetimeIndex(w.index)
        else:
            w = s3._factor_wide((d / "factor.py").read_text(), panel)
            w.to_parquet(p)
        w.index.name, w.columns.name = "begin", "secid"
        wides[fid] = w
        if i % 50 == 0 or i == len(recs):
            print(f"  вайды: {i}/{len(recs)}", flush=True)
    print(f"вайдов: {len(wides)} за {time.time() - t0:.0f}с", flush=True)

    # --- полная матрица X (день x бумага, float32) и таргет ------------------
    t0 = time.time()
    ret = panel["ret"].unstack("secid")
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = target.shift(-skip)
    X_all = pd.DataFrame({fid: w.stack(future_stack=True)
                          for fid, w in wides.items()}).astype(np.float32)
    X_all = X_all.sort_index()
    y_all = fwd.stack(future_stack=True).reindex(X_all.index)
    dates_all = X_all.index.get_level_values(0)
    print(f"X: {X_all.shape}, skip={skip}, за {time.time() - t0:.0f}с",
          flush=True)

    def daily_rank_ic(pred: np.ndarray, y: pd.Series) -> float:
        df = pd.DataFrame({"d": y.index.get_level_values(0),
                           "p": pred, "y": y.to_numpy()})
        ics = []
        for _, g in df.groupby("d"):
            if len(g) >= 5:
                ics.append(g["p"].rank().corr(g["y"].rank()))
        return float(np.nanmean(ics)) if ics else float("nan")

    def fit_predict(params: dict, tr_mask, pr_rows) -> np.ndarray:
        model = lgb.LGBMRegressor(**params, n_jobs=4, verbose=-1)
        Xtr, ytr = X_all[tr_mask], y_all[tr_mask]
        model.fit(Xtr, ytr)
        return model.predict(pr_rows)

    # --- walk-forward --------------------------------------------------------
    comp_cache = out_dir / f"composite_{ARM}.parquet"
    t_wf = time.time()
    if comp_cache.is_file():
        comp = pd.read_parquet(comp_cache)
        comp.index = pd.DatetimeIndex(comp.index)
        print(f"композит из кэша: {comp_cache} {comp.shape}", flush=True)
        n_refits = -1
    else:
        preds: list[pd.Series] = []
        lookback = args.train_bars + args.val_bars
        starts = list(range(lookback, len(bars), args.apply_bars))
        for step, i in enumerate(starts, 1):
            # отрезок обучения кандидатов, пурж skip перед отрезком подбора
            it_bars = bars[i - lookback: i - args.val_bars - skip]
            # отрезок подбора (на нём же финальный фит), пурж перед применением
            iv_bars = bars[i - args.val_bars: i - skip]
            ap_bars = bars[i: i + args.apply_bars]
            has_y = y_all.notna().to_numpy()
            it_mask = (dates_all >= it_bars[0]) & (dates_all <= it_bars[-1]) \
                & has_y
            iv_mask = (dates_all >= iv_bars[0]) & (dates_all <= iv_bars[-1]) \
                & has_y
            # начало панели: таргет пуст, пока не набралось окно беты для
            # резидуализации; такие блоки пропускаются (композит без прогноза)
            if it_mask.sum() < 200 or iv_mask.sum() < 200:
                if step % 10 == 0 or step == 1:
                    print(f"  wf {step}/{len(starts)}: мало обучающих строк "
                          f"(train {int(it_mask.sum())}, "
                          f"val {int(iv_mask.sum())}), пропуск", flush=True)
                continue
            X_iv, y_iv = X_all[iv_mask], y_all[iv_mask]

            def objective(trial: "optuna.Trial") -> float:
                params = {
                    "num_leaves": trial.suggest_int("num_leaves", 3, 31),
                    "learning_rate": trial.suggest_float(
                        "learning_rate", 0.01, 0.2, log=True),
                    "n_estimators": trial.suggest_int("n_estimators", 50, 300),
                    "min_child_samples": trial.suggest_int(
                        "min_child_samples", 5, 100),
                    "colsample_bytree": trial.suggest_float(
                        "colsample_bytree", 0.5, 1.0),
                    "reg_lambda": trial.suggest_float(
                        "reg_lambda", 1e-3, 10.0, log=True),
                }
                v = daily_rank_ic(fit_predict(params, it_mask, X_iv), y_iv)
                return v if v == v else -1.0

            study = optuna.create_study(
                direction="maximize",
                sampler=optuna.samplers.TPESampler(seed=step))
            study.optimize(objective, n_trials=args.trials)
            pr_mask = (dates_all >= ap_bars[0]) & (dates_all <= ap_bars[-1])
            pr_rows = X_all[pr_mask]
            # финальная модель: лучшие параметры, обучение на свежем отрезке
            # подбора (последние val-bars баров перед применением)
            scores = fit_predict(study.best_params, iv_mask, pr_rows)
            preds.append(pd.Series(scores, index=pr_rows.index))
            if step % 10 == 0 or step == len(starts):
                print(f"  wf {step}/{len(starts)}: применение "
                      f"{ap_bars[0].date()}..{ap_bars[-1].date()}, "
                      f"inner_ic={study.best_value:+.3f}, "
                      f"{time.time() - t_wf:.0f}с", flush=True)
        n_refits = len(starts)
        comp = pd.concat(preds).sort_index().unstack("secid")
        comp.index.name, comp.columns.name = "begin", "secid"
        comp.to_parquet(comp_cache)
        print(f"композит {comp.shape} за {time.time() - t_wf:.0f}с, "
              f"кэш {comp_cache}", flush=True)

    # --- бенчмарки и карты окон (механика combiners_b2_k3n2.py) --------------
    ruo_full = ruonia_daily_rate(panel)
    mcftrr_full = load_benchmark("train_val_test")
    imoex_full = panel["imoex"].groupby(level="begin").first()

    def _write_benchmarks(win: str, idx: pd.DatetimeIndex) -> None:
        bp = out_dir / f"benchmarks_{win}.csv"
        if bp.is_file():
            return
        mcftrr = mcftrr_full.reindex(idx).ffill()
        imoex = imoex_full.reindex(idx).ffill()
        ruo = ruo_full.reindex(idx).fillna(0.0).copy()
        if len(ruo):
            ruo.iloc[0] = 0.0
        pd.DataFrame({
            "mcftrr_ret": mcftrr.pct_change().fillna(0.0),
            "imoex_ret": imoex.pct_change().fillna(0.0),
            "ruonia_ret": ruo,
        }).to_csv(bp)

    t0 = time.time()
    cards = {}
    for win, (start, stop) in windows.items():
        panel_win = panel if stop >= sim_stop else panel[begin_lv <= stop]
        res = simulate_beta_neutral(comp, panel_win, sim_start=start,
                                    sim_stop=stop, top_k=args.k,
                                    n_drop=args.n_drop)
        net = res.net
        equity = (1.0 + net).cumprod()
        path = equity.to_numpy()
        ruo_win = ruo_full.reindex(net.index).fillna(0.0).copy()
        if len(ruo_win):
            ruo_win.iloc[0] = 0.0
        n_days = max(len(path), 1)
        cagr = float(path[-1] ** (ANNUAL_BARS / n_days) - 1.0) if len(path) else 0.0
        ruo_cagr = float(np.prod(1.0 + ruo_win.to_numpy())
                         ** (ANNUAL_BARS / n_days) - 1.0)
        ulcer = float(_ulcer_index(path))
        raw = net.to_numpy()
        downside = raw[raw < 0]
        sortino = (float(raw.mean() / downside.std(ddof=1) * np.sqrt(ANNUAL_BARS))
                   if downside.size > 2
                   and float(downside.std(ddof=1)) > 1e-12 else float("nan"))
        m = {kk: float(v) for kk, v in res.metrics.items()
             if isinstance(v, (int, float, np.floating))}
        m["net_pnl"] = float(path[-1] - 1.0)
        m.update({"cagr": cagr, "ruonia_cagr": ruo_cagr, "ulcer": ulcer,
                  "martin": float((cagr - ruo_cagr) / max(ulcer, 1e-3)),
                  "sortino": sortino,
                  "calmar": float(calmar_from_path(path))})
        pd.DataFrame({"net": net, "equity": equity}).to_csv(
            out_dir / f"daily_{ARM}_{win}.csv")
        _write_benchmarks(win, net.index)
        cards[win] = {"start": str(start.date()), "stop": str(stop.date()),
                      "n_days": int(len(net.index)), **m}
    row = {"set": set_name, "arm": ARM, "book": "b2",
           "k": args.k, "n_drop": args.n_drop, "fee_bps": float(FEE * 1e4),
           "fit": (f"walk-forward lightgbm: обучение кандидатов "
                   f"{args.train_bars} бар, подбор optuna {args.trials} "
                   f"трейлов по rank IC на следующих {args.val_bars} барах, "
                   f"финальный фит на свежих {args.val_bars} барах, применение "
                   f"{args.apply_bars} бар (пуржи {skip}); каждый прогноз "
                   f"вневыборочный"),
           "wf": {"train_bars": args.train_bars, "val_bars": args.val_bars,
                  "apply_bars": args.apply_bars,
                  "trials": args.trials, "skip": int(skip),
                  "n_refits": n_refits},
           "windows": cards,
           "seconds": round(time.time() - t_wf, 1)}
    res_path.write_text(json.dumps(row, indent=2, ensure_ascii=False,
                                   default=float))
    brief = " ".join(f"{w}={c['net_pnl']:+.1%}" for w, c in cards.items())
    print(f"{ARM}: {brief} (симуляции {time.time() - t0:.0f}с)", flush=True)
    print(f"выход: {res_path}", flush=True)


if __name__ == "__main__":
    main()
