#!/usr/bin/env python
"""Гонка комбайнеров на книге B2 k=3/n_drop=2 по пяти окнам бэктеста.

Отличие от holdout26_combiners_val.py: пара (k, n_drop) не выбирается по свипу,
а зафиксирована боевой связкой B2 k=3/n_drop=2 (дефолт scripts/backtest.py), и
карты считаются не на одном VAL, а на пяти окнах: fit 2014-2022, val 2023-2024,
w202501 / w202601 / w202603 от своей даты до конца панели. Механика окон
повторяет scripts/backtest.py: композит один раз на всю панель, правый край окна
режется по индексу, левый край панели не трогается (гейт MIN_HISTORY_BARS=250).

Комбайнеры те же 9: equal_rank_fit (П-21 со знаками FIT, без обучения), ic_blend,
ridge, elasticnet, lightgbm, xgboost, logreg, lambdarank, alstm. Обучаемые
фитятся ТОЛЬКО на TRAIN (<= 2022-12-31, recency halflife 252, код стадии 3),
поэтому окно fit для них in-sample. equal_rank_fit берёт композит fit-свипа
файлом и служит якорем паритета: его карты обязаны совпасть с
experiments/exp_22/backtest/b2/metrics.csv (тот же композит, та же механика).

Комиссия книги B2 берётся из env ALPHA_TK_FEE_BPS (дефолт 3 бп за сторону),
ключа CLI нет: simulate_beta_neutral читает константу модуля.

Выход: experiments/holdout26_combiners/b2_k<k>n<n>/
  composite_<arm>.parquet      кэш композита на всю панель (скип фита)
  <arm>__b2k3n2.json           метрики комбайнера по окнам = маркер скипа
  daily_<arm>_<win>.csv        дневные net и equity
  benchmarks_<win>.csv         дневные mcftrr_ret / imoex_ret / ruonia_ret
Вайды факторов кэшируются в experiments/holdout26_combiners/wides/<set>/
(общий кэш со старой гонкой). Инвалидация: смена ARM_PARAMS или панели
требует удалить composite_<arm>.parquet и <arm>__b2k3n2.json руками.

Запуск (долгий из-за вайдов, только tmux):
    PYTHONPATH=src .venv/bin/python scripts/combiners_b2_k3n2.py --exp 22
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
ML_ARMS = ["equal_rank_fit", "ic_blend", "ridge", "elasticnet",
           "lightgbm", "xgboost", "logreg", "lambdarank"]
NN_ARMS = ["alstm"]
ARM_PARAMS: dict[str, dict] = {
    "ridge": {"alpha": 1.0},
    "elasticnet": {"alpha": 1e-3, "l1_ratio": 0.5},
    "lightgbm": {"num_leaves": 7, "learning_rate": 0.05, "n_estimators": 100},
    "lambdarank": {"num_leaves": 15, "learning_rate": 0.05, "n_estimators": 100},
    "xgboost": {}, "logreg": {},
}
# окна как в scripts/backtest.py: None вместо правого края = конец панели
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


def _sign(rec: dict) -> float:
    for key in ("rank_icir_val", "rank_ic"):
        v = rec.get(key)
        if v is not None and v == v:
            return 1.0 if float(v) >= 0 else -1.0
    return 1.0


def main() -> None:
    ap = argparse.ArgumentParser(
        description="гонка комбайнеров на B2 с фиксированной парой (k, n_drop)")
    ap.add_argument("--exp", type=int, default=22)
    ap.add_argument("--arms", default="all",
                    help="all | ml | nn | перечень комбайнеров через запятую")
    ap.add_argument("--windows", default=",".join(WINDOW_DEFS),
                    help="окна через запятую (дефолт все пять)")
    ap.add_argument("--k", type=int, default=3, help="имён на ногу")
    ap.add_argument("--n-drop", type=int, default=2, help="замен за бар")
    ap.add_argument("--factors", default=None,
                    help="каталог факторов (дефолт experiments/exp_<N>/selected)")
    ap.add_argument("--tag", default="",
                    help="суффикс выходного каталога, например strong "
                         "(выход b2_k3n2_strong)")
    ap.add_argument("--anchor", default=None,
                    help="корень прогона backtest.py: композит equal_rank_fit, "
                         "кэш знаков и паритет (дефолт "
                         "experiments/exp_<N>/backtest[_<tag>])")
    args = ap.parse_args()
    if args.arms == "all":
        arms = ML_ARMS + NN_ARMS
    elif args.arms == "ml":
        arms = list(ML_ARMS)
    elif args.arms == "nn":
        arms = list(NN_ARMS)
    else:
        arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    win_names = [w.strip() for w in args.windows.split(",") if w.strip()]
    for w in win_names:
        if w not in WINDOW_DEFS:
            raise SystemExit(f"неизвестное окно '{w}' "
                             f"(есть: {','.join(WINDOW_DEFS)})")

    _bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))
    helper_dir = os.environ.get("ALPHA_HELPER_DIR")
    if helper_dir:
        sys.path.insert(0, helper_dir)

    import numpy as np
    import pandas as pd
    import run_stage3 as s3
    from foundation.panel_loader import load_panel, load_benchmark
    from foundation.market_series import ruonia_daily_rate, ic_target
    from foundation.splits import SIM_START, TRAIN_END
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.annualization import ANNUAL_BARS
    from foundation.scoring import calmar_from_path
    from foundation.holdout_lock import require_unlocked
    from factor_research.ic_metrics import icir, ic_series
    from factor_portfolio.topk_sim import _ulcer_index
    from factor_portfolio.beta_neutral import simulate_beta_neutral, FEE

    require_unlocked(args.exp)

    set_name = f"exp_{args.exp}"
    suffix = f"_{args.tag}" if args.tag else ""
    out_dir = COMB_ROOT / f"b2_k{args.k}n{args.n_drop}{suffix}"
    out_dir.mkdir(parents=True, exist_ok=True)
    anchor = Path(args.anchor) if args.anchor else \
        ROOT / "experiments" / set_name / f"backtest{suffix}"
    print(f"книга B2 k={args.k} n_drop={args.n_drop}, комиссия {FEE * 1e4:g} бп "
          f"(env ALPHA_TK_FEE_BPS={os.environ.get('ALPHA_TK_FEE_BPS', 'не задан')})",
          flush=True)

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

    # --- вайды факторов на полной панели (общий кэш со старой гонкой) --------
    t0 = time.time()
    base = Path(args.factors) if args.factors else \
        ROOT / "experiments" / set_name / "selected"
    # кэш вайдов keyed по fid и общий для наборов-подмножеств (strong и т.п.)
    cache = COMB_ROOT / "wides" / set_name
    cache.mkdir(parents=True, exist_ok=True)
    recs = {d.name: d for d in sorted(base.iterdir())
            if d.is_dir() and (d / "factor.py").exists()}
    wides: dict[str, pd.DataFrame] = {}
    signs: dict[str, float] = {}
    for i, (fid, d) in enumerate(recs.items(), 1):
        p = cache / f"{fid}.parquet"
        if p.is_file():
            w = pd.read_parquet(p)
            w.index = pd.DatetimeIndex(w.index)
        else:
            w = s3._factor_wide((d / "factor.py").read_text(), panel)
            w.to_parquet(p)
        wides[fid] = w
        signs[fid] = _sign(json.loads((d / "metrics.json").read_text()))
        if i % 50 == 0 or i == len(recs):
            print(f"  вайды: {i}/{len(recs)}", flush=True)
    # отдельные факторы возвращают wide без имён уровней; без нормализации
    # stack/unstack ладдера падает с KeyError 'Level secid not found'
    for w in wides.values():
        w.index.name = "begin"
        w.columns.name = "secid"
    print(f"вайдов: {len(wides)} за {time.time() - t0:.0f}с", flush=True)

    # --- обучающая матрица TRAIN (код стадии 3) ------------------------------
    t0 = time.time()
    ret = panel["ret"].unstack("secid")
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = target.shift(-skip)
    wides_fit = {fid: w.loc[:TRAIN_END] for fid, w in wides.items()}
    X_tr = pd.DataFrame({fid: w.stack(future_stack=True)
                         for fid, w in wides_fit.items()})
    y_tr = fwd.stack(future_stack=True).reindex(X_tr.index)
    keep = y_tr.notna()
    xy = (X_tr[keep], y_tr[keep])
    print(f"train xy: {xy[0].shape} за {time.time() - t0:.0f}с", flush=True)

    def _equal_rank(ws: dict[str, pd.DataFrame],
                    sgn: dict[str, float]) -> pd.DataFrame:
        n = max(len(ws), 1)
        out = None
        for fid, F in ws.items():
            r = F.rank(axis=1, pct=True)
            term = (r.sub(r.mean(axis=1), axis=0)) * (sgn[fid] / n)
            out = term if out is None else out.add(term, fill_value=0.0)
        return out

    def _signs_fit() -> dict[str, float]:
        """Знаки sign(rank_icir) на FIT-окне SIM_START..TRAIN_END (код stage2)."""
        for cache_p in (anchor / "signs_fit.json", out_dir / "signs_fit.json"):
            if cache_p.is_file():
                return {k: float(v) for k, v in
                        json.loads(cache_p.read_text()).items()}
        fit_dates = trim_window_tail(
            ret.index[(ret.index >= SIM_START) & (ret.index <= TRAIN_END)])
        fwd_fit = target.loc[fit_dates].shift(-skip)
        out = {}
        for i, (fid, w) in enumerate(wides.items(), 1):
            F_fit = w.reindex(index=fit_dates, columns=fwd_fit.columns)
            v = float(icir(F_fit, fwd_fit, method="spearman"))
            if v != v:
                v = float(ic_series(F_fit, fwd_fit, method="spearman").mean())
            out[fid] = 1.0 if (v != v or v >= 0) else -1.0
            if i % 100 == 0 or i == len(wides):
                print(f"  знаки FIT: {i}/{len(wides)}", flush=True)
        (out_dir / "signs_fit.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=0))
        return out

    # --- бенчмарки (дневные доходности, окно режется по индексу net) ---------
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

    def _card(comp: pd.DataFrame, win: str, start: pd.Timestamp,
              stop: pd.Timestamp, tag: str) -> dict:
        """Метрики окна по механике scripts/backtest.py (b2-ветка)."""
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
            out_dir / f"daily_{tag}_{win}.csv")
        _write_benchmarks(win, net.index)
        return {"start": str(start.date()), "stop": str(stop.date()),
                "n_days": int(len(net.index)), **m}

    for arm in arms:
        res_path = out_dir / f"{arm}__b2k3n2.json"
        if res_path.is_file():
            print(f"{arm}: уже посчитан, пропуск", flush=True)
            continue
        t0 = time.time()
        try:
            comp_cache = out_dir / f"composite_{arm}.parquet"
            if comp_cache.is_file():
                comp = pd.read_parquet(comp_cache)
                comp.index = pd.DatetimeIndex(comp.index)
                fit_note = "композит из кэша"
            elif arm == "equal_rank_fit":
                # тот же файл, что торгует scripts/backtest.py (для базового
                # набора он побайтно равен composite_p21fit sweep_fit):
                # паритет без артефактов порядка суммирования
                candidates = [anchor / "composite_fit.parquet"]
                if not args.factors:
                    candidates.append(
                        ROOT / "experiments" / "holdout26_b1" / "sweep_fit"
                        / set_name / "composite_p21fit.parquet")
                comp = None
                for comp_p in candidates:
                    if comp_p.is_file():
                        comp = pd.read_parquet(comp_p)
                        comp.index = pd.to_datetime(comp.index)
                        break
                if comp is None:
                    comp = _equal_rank(wides, _signs_fit())
                fit_note = ("без обучения (равные ранги, знаки sign(rank_icir) "
                            "с FIT 2014-2022)")
            elif arm in NN_ARMS:
                from factor_portfolio.nn_combiner import NNCombiner
                nn = NNCombiner(arm).fit(wides_fit, fwd.loc[:TRAIN_END],
                                         seed=0,
                                         recency_halflife=s3.RECENCY_HALFLIFE)
                comp = nn.predict_wide(wides)
                fit_note = (f"NN fit на TRAIN, lookback {nn.lookback}, "
                            f"hidden {nn.hidden}")
            else:
                cmb = s3._fit_ladder(arm, {}, params=ARM_PARAMS.get(arm), xy=xy)
                comp = s3._composite_on_panel("ladder", panel, {}, signs,
                                              cmb, wides=wides)
                fit_note = (f"ладдер {arm} на TRAIN, recency {s3.RECENCY_HALFLIFE}"
                            + (f", фолбэк в {cmb.mode}" if cmb.mode != arm else ""))
            if not comp_cache.is_file():
                comp.to_parquet(comp_cache)
            cards = {win: _card(comp, win, start, stop, arm)
                     for win, (start, stop) in windows.items()}
            row = {"set": set_name, "arm": arm, "book": "b2",
                   "k": args.k, "n_drop": args.n_drop,
                   "fee_bps": float(FEE * 1e4), "fit": fit_note,
                   "windows": cards,
                   "seconds": round(time.time() - t0, 1)}
            res_path.write_text(json.dumps(row, indent=2, ensure_ascii=False,
                                           default=float))
            brief = " ".join(f"{w}={c['net_pnl']:+.1%}"
                             for w, c in cards.items())
            print(f"{arm}: {brief} ({row['seconds']:.0f}с)", flush=True)
        except Exception as exc:  # noqa: BLE001 - один комбайнер не роняет остальные
            print(f"{arm}: FAILED {type(exc).__name__}: {exc}", flush=True)

    # --- паритет якоря: equal_rank_fit против scripts/backtest.py ------------
    er_path = out_dir / "equal_rank_fit__b2k3n2.json"
    ref_csv = anchor / "b2" / "metrics.csv"
    if (args.k, args.n_drop) == (3, 2) and er_path.is_file() and ref_csv.is_file():
        er = json.loads(er_path.read_text())
        ref = pd.read_csv(ref_csv, index_col=0)
        for win in windows:
            if win not in ref.index or win not in er["windows"]:
                continue
            want = float(ref.loc[win, "net_pnl"])
            got = er["windows"][win]["net_pnl"]
            # metrics.csv пишется с float_format %.6g: сверка с тем же огрублением
            ok = abs(want - float(f"{got:.6g}")) <= abs(want) * 1e-5 + 1e-8
            print(f"паритет equal_rank_fit {win}: backtest={want:+.4%} "
                  f"got={got:+.4%} {'OK' if ok else 'РАСХОЖДЕНИЕ'}", flush=True)
        sweep_m = (ROOT / "experiments" / "holdout26_b2" / "sweep_fit" /
                   set_name / "metrics.json")
        if not args.factors and sweep_m.is_file():
            cell = json.loads(sweep_m.read_text())[
                "windows"]["val"]["combos"].get("k3n2")
            if cell and "val" in er["windows"]:
                want = float(cell["net_pnl"])
                got = er["windows"]["val"]["net_pnl"]
                ok = abs(want - got) < 1e-9
                print(f"паритет equal_rank_fit val против sweep_fit k3n2: "
                      f"sweep={want:+.4%} got={got:+.4%} "
                      f"{'OK' if ok else 'РАСХОЖДЕНИЕ'}", flush=True)
    print(f"выход: {out_dir}", flush=True)


if __name__ == "__main__":
    main()
