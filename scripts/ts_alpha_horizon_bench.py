#!/usr/bin/env python
"""ts_alpha: проверка горизонта метки и магнитудной регрессии, режим A.

Сетка: схема разметки {cls: тернарная классификация, reg: регрессия
величины} x горизонт H {1, 5, 10} заработанных баров. H=1 с cls: базовая
линия действующего контура. Признаки и band_q/q_sig: из прогона --baseline
(по умолчанию v3_tsic: топ-100 по |ts_ic| на FIT).

Конвенции:
  цель: fwd_H(t) = компаунд-доходность баров t+2 .. t+1+H;
  эмбарго: H+1 бар (последняя обучающая метка реализована строго до
  первого торгового решения), при H=1 совпадает с действующими 2 барами;
  позиция: pos_t = (1/H) * sum_{j=2..H+1} s_{t-j} (перекрывающиеся
  сигналы равными долями; при H=1 это pos_t = s_{t-2}, режим A);
  pnl_t = pos_t * ret_t - fee * |pos_t - pos_{t-1}|;
  точность: знак s_tau против знака fwd_H(tau), лонги и шорты раздельно.

Стадии: run (сигналы) и report (метрики + summary), идемпотентно.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

import lightgbm as lgb                                               # noqa: E402

from foundation.market_series import ruonia_daily_rate               # noqa: E402
from foundation.panel_loader import load_panel                       # noqa: E402
from ts_alpha.config import DEFAULT_CONFIG, RunPaths                 # noqa: E402
from ts_alpha.dataset import Window, make_labels, quarter_windows    # noqa: E402
from ts_alpha.features import load_features, stock_frame             # noqa: E402
from ts_alpha.metrics import SLICES, bh_fdr, slice_mask, stream_metrics  # noqa: E402
from ts_alpha.model import fit_window as cls_fit, score as cls_score  # noqa: E402
from ts_alpha.signals import _usable, signal_from_m                  # noqa: E402
from ts_alpha.tune import load_params                                # noqa: E402

CFG = DEFAULT_CONFIG
HORIZONS = (1, 5, 10)
SCHEMES = ("cls", "reg")

_G: dict = {}


def _log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def fwd_horizon(ret: pd.Series, h: int) -> pd.Series:
    """Compound return of bars t+2 .. t+1+h, NaN unless all h bars exist."""
    lg = np.log1p(ret).shift(-2)
    s = lg.rolling(h, min_periods=h).sum().shift(-(h - 1))
    return np.expm1(s)


def _reg_fit(X_tr, y_tr, X_val, y_val, params: dict, seed: int):
    """LightGBM magnitude regression with the tuned tree HPs."""
    if len(X_tr) == 0:
        return None
    base = {"objective": "regression", "metric": "l2", "verbosity": -1,
            "num_threads": 1, "seed": seed, "deterministic": True,
            "force_row_wise": True, "feature_pre_filter": False}
    base.update({k: v for k, v in params.items()
                 if k in ("num_leaves", "min_data_in_leaf", "learning_rate",
                          "feature_fraction", "lambda_l2")})
    dtrain = lgb.Dataset(X_tr.values, label=y_tr.values, free_raw_data=True)
    callbacks = [lgb.log_evaluation(0)]
    valid_sets = []
    if len(X_val) >= 10:
        valid_sets = [lgb.Dataset(X_val.values, label=y_val.values,
                                  reference=dtrain)]
        callbacks.append(lgb.early_stopping(50, verbose=False))
    return lgb.train(base, dtrain, num_boost_round=400,
                     valid_sets=valid_sets or None, callbacks=callbacks)


def _reg_score(booster, X: pd.DataFrame) -> pd.Series:
    if booster is None or len(X) == 0:
        return pd.Series(np.nan, index=X.index)
    pred = booster.predict(X.values, num_iteration=booster.best_iteration or None)
    out = pd.Series(pred, index=X.index)
    out[X.isna().all(axis=1)] = np.nan
    return out


def _walkforward(scheme: str, h: int, X: pd.DataFrame, fwd: pd.Series,
                 windows: list[Window], params: dict, seed: int) -> pd.DataFrame:
    band_q = float(params.get("band_q", 0.30))
    q_sig = float(params.get("q_sig", 0.0))
    parts = []
    for w in windows:
        usable = (fwd.reindex(w.train_dates).notna()
                  & X.reindex(w.train_dates).notna().any(axis=1))
        if int(usable.sum()) < CFG.min_train_bars:
            continue
        X_out = X.reindex(w.trade_dates)
        if scheme == "cls":
            y, theta = make_labels(fwd, w.train_dates, band_q)
            X_tr, y_tr = _usable(X, y, w.inner_train_dates)
            X_val, y_val = _usable(X, y, w.inner_val_dates)
            booster = cls_fit(X_tr, y_tr, X_val, y_val, params, seed=seed)
            m = cls_score(booster, X_out)
            m_val = cls_score(booster, X_val).dropna()
        else:
            X_tr, y_tr = _usable(X, fwd, w.inner_train_dates)
            X_val, y_val = _usable(X, fwd, w.inner_val_dates)
            theta = float("nan")
            booster = _reg_fit(X_tr, y_tr, X_val, y_val, params, seed)
            m = _reg_score(booster, X_out)
            m_val = _reg_score(booster, X_val).dropna()
        thr = (float(np.quantile(np.abs(m_val.values), q_sig))
               if len(m_val) else float("inf"))
        s = signal_from_m(m, thr)
        parts.append(pd.DataFrame({"m": m, "s": s, "thr": thr, "theta": theta,
                                   "quarter": w.quarter}))
    if not parts:
        return pd.DataFrame(columns=["m", "s", "thr", "theta", "quarter"])
    return pd.concat(parts).sort_index()


def overlap_pnl(s: pd.Series, ret: pd.Series, h: int, fee: float) -> pd.Series:
    """pos_t = mean of signals aged 2..h+1 bars; fee on position turnover.

    The turnover leg is booked at its fill bar t (|pos_{t+1} - pos_t|),
    matching exec_modes.mode_a_stream exactly at h=1.
    """
    s = s.reindex(ret.index).fillna(0.0)
    pos = sum(s.shift(j) for j in range(2, h + 2)) / float(h)
    pos = pos.fillna(0.0)
    dpos = pos.diff().abs().shift(-1).fillna(0.0)
    return pos * ret.fillna(0.0) - fee * dpos


def _task(job: tuple[str, int, str]) -> str:
    scheme, h, sid = job
    out = _G["out_root"] / f"{scheme}_h{h}" / f"signals_{sid}.parquet"
    if out.exists():
        return "skip"
    X = stock_frame(_G["features"], sid).replace([np.inf, -np.inf], np.nan)
    ret = _G["ret_wide"][sid]
    params = load_params(_G["tuning_dir"], sid, _G["pooled"])
    df = _walkforward(scheme, h, X, fwd_horizon(ret, h),
                      _G["windows"][h], params, CFG.seed)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out)
    return "done"


def _accuracy(s: pd.Series, fwd: pd.Series, h: int = 1) -> dict:
    """Точность по всем сигнальным барам; p-value по прореженной подвыборке
    (каждый h-й сигнальный бар): перекрывающиеся H-барные исходы делят
    h-1 общих баров, и биномиальный тест на полной выборке завышает
    значимость примерно в h раз."""
    known = fwd.reindex(s.index).notna()
    out: dict[str, float] = {"n_signals": int((s != 0).sum())}
    for side, mask, good in (("long", (s > 0) & known, fwd > 0),
                             ("short", (s < 0) & known, fwd < 0)):
        n = int(mask.sum())
        hits = good.reindex(s.index).fillna(False) & mask
        k = int(hits.sum())
        out[f"n_{side}"] = n
        out[f"acc_{side}"] = k / n if n else float("nan")
        idx = s.index[mask]
        thin = idx[::max(h, 1)]
        n_t = len(thin)
        k_t = int(hits.reindex(thin).sum())
        out[f"p50_{side}"] = (float(binomtest(k_t, n_t, 0.5).pvalue)
                              if n_t else float("nan"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["run", "report", "all"])
    ap.add_argument("--out", default=str(ROOT / "experiments" / "ts_alpha_hbench"))
    ap.add_argument("--baseline",
                    default=str(ROOT / "experiments" / "ts_alpha_v3_tsic"))
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--stocks", default="")
    ap.add_argument("--horizons", default="",
                    help="comma-separated override, e.g. 21,42")
    args = ap.parse_args()

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    base = RunPaths(Path(args.baseline))
    stocks = [s for s in args.stocks.split(",") if s] or None
    global HORIZONS
    if args.horizons:
        HORIZONS = tuple(int(x) for x in args.horizons.split(","))

    panel = load_panel("train_val_test", include_warmup=False)
    ret_wide = panel["ret"].unstack("secid")
    from foundation.universe import liquid_mask
    mask = liquid_mask(panel)
    enough = mask.sum(axis=0) >= (CFG.min_train_bars + CFG.inner_val_bars)
    secids = stocks or sorted(mask.columns[enough])

    if args.stage in ("run", "all"):
        top = json.loads((base.ranking / "top100.json").read_text())["seeds"]
        pooled = json.loads((base.tuning / "pooled_params.json").read_text())
        windows = {h: quarter_windows(ret_wide.index,
                                      replace(CFG, embargo=h + 1))
                   for h in HORIZONS}
        _G.update(features=load_features(base.features, top),
                  ret_wide=ret_wide, windows=windows, pooled=pooled,
                  tuning_dir=base.tuning, out_root=out_root)
        jobs = [(sch, h, s) for sch in SCHEMES for h in HORIZONS
                for s in secids
                if not (out_root / f"{sch}_h{h}" / f"signals_{s}.parquet").exists()]
        _log(f"run: {len(jobs)} jobs (schemes {SCHEMES} x H {HORIZONS} "
             f"x {len(secids)} stocks)")
        (out_root / "hbench_meta.json").write_text(json.dumps(
            {"baseline": str(base.root), "horizons": HORIZONS,
             "schemes": SCHEMES, "n_stocks": len(secids),
             "argv": sys.argv[1:]}, indent=1))
        t0 = time.time()
        done = 0
        with ProcessPoolExecutor(max_workers=args.procs) as ex:
            for _msg in ex.map(_task, jobs, chunksize=1):
                done += 1
                if done % 20 == 0:
                    _log(f"run: {done}/{len(jobs)} "
                         f"({(time.time() - t0) / 60:.0f} min)")
        _log(f"run: all {len(jobs)} done in {(time.time() - t0) / 60:.1f} min")

    if args.stage in ("report", "all"):
        ruonia = ruonia_daily_rate(panel)
        rows = []
        for sch in SCHEMES:
            for h in HORIZONS:
                d = out_root / f"{sch}_h{h}"
                for sid in secids:
                    f = d / f"signals_{sid}.parquet"
                    if not f.exists():
                        continue
                    sig = pd.read_parquet(f)
                    ret = ret_wide[sid]
                    s = (sig["s"].reindex(ret.index).fillna(0.0) if len(sig)
                         else pd.Series(0.0, index=ret.index))
                    pnl = overlap_pnl(s, ret, h, CFG.fee)
                    fwd = fwd_horizon(ret, h)
                    for which in SLICES:
                        pm = slice_mask(pnl.index, which)
                        sm = slice_mask(s.index, which)
                        rows.append({"scheme": sch, "h": h, "secid": sid,
                                     "slice": which}
                                    | stream_metrics(pnl[pm.values], ruonia)
                                    | _accuracy(s[sm.values], fwd, h))
        df = pd.DataFrame(rows)
        # акции без сигналов в срезе: риск-метрики не определены,
        # сентинель -10 из sharpe_from_returns не должен попадать в медианы
        _flat = df["active_days"] == 0
        df.loc[_flat, [c for c in ("sharpe_raw", "sharpe", "sortino",
                       "calmar", "cagr") if c in df.columns]] = np.nan
        for side in ("long", "short"):
            df[f"fdr_reject_{side}"] = False
            for key, grp in df.groupby(["scheme", "h", "slice"]):
                fdr = bh_fdr(grp.set_index("secid")[f"p50_{side}"])
                if fdr.empty:
                    continue
                df.loc[grp.index, f"fdr_reject_{side}"] = \
                    fdr["reject"].fillna(False).values
        df.to_csv(out_root / "hbench_metrics.csv", index=False)
        lines = ["# ts_alpha horizon x labeling bench (overlap mode A)\n"]
        for which in SLICES:
            sub = df[df["slice"] == which]
            if sub.empty:
                continue
            g = sub.groupby(["scheme", "h"])
            tab = pd.DataFrame({
                "acc_long_med": g["acc_long"].median(),
                "acc_short_med": g["acc_short"].median(),
                "sharpe_raw_med": g["sharpe_raw"].median(),
                "net_pnl_med": g["net_pnl"].median(),
                "sharpe_raw>0": g["sharpe_raw"].apply(lambda x: (x > 0).mean()),
                "fdr_long": g["fdr_reject_long"].sum(),
                "fdr_short": g["fdr_reject_short"].sum(),
                "n": g.size(),
            }).round(3)
            lines += [f"\n## slice: {which}\n", "```\n" + tab.to_string() + "\n```", ""]
        (out_root / "summary.md").write_text("\n".join(lines))
        _log("report: hbench_metrics.csv + summary.md written")


if __name__ == "__main__":
    main()
