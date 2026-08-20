#!/usr/bin/env python
"""ts_alpha: сравнение классификаторов и окон walk-forward, режим A.

Сетка: модели {lgbm, xgb, catboost, rf, logreg} x окна train_bars
{252, 504, 756, 1008, expanding}. Всё остальное как в базовом контуре
ts_alpha_v1: те же топ-100 признаков, те же квартальные торговые блоки,
inner_val 63, эмбарго 2, метки и порог сигнала по band_q / q_sig из
пер-акционного тюнинга v1 (одинаковые для всех моделей). Модельные
гиперпараметры: lgbm берёт тюненные v1, остальные фиксированные
разумные (отдельный Optuna на модель не гоняется, это скрининг).

Стадии (идемпотентно, артефакты под --out):
  run     сигналы по сетке -> <out>/<model>_<window>/signals_<sid>.parquet
  report  метрики (accuracy, mode-A pnl, срезы full/val/test, BH-FDR)
          -> bench_metrics.csv, summary.md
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.panel_loader import load_panel                       # noqa: E402
from ts_alpha.config import DEFAULT_CONFIG, RunPaths                 # noqa: E402
from ts_alpha.dataset import Window, make_labels, quarter_windows    # noqa: E402
from ts_alpha.exec_modes import mode_a_stream                        # noqa: E402
from ts_alpha.features import load_features, stock_frame             # noqa: E402
from ts_alpha.metrics import SLICES, bh_fdr, slice_cards             # noqa: E402
from ts_alpha.model import fit_window as lgb_fit_window              # noqa: E402
from ts_alpha.model import score as lgb_score                        # noqa: E402
from ts_alpha.signals import _usable, signal_from_m                  # noqa: E402
from ts_alpha.tune import load_params                                # noqa: E402

CFG = DEFAULT_CONFIG
BASELINE_RUN = ROOT / "experiments" / "ts_alpha_v1"

WINDOW_GRID: dict[str, int] = {
    "w252": 252, "w504": 504, "w756": 756, "w1008": 1008,
    "expanding": 100_000,
}
MODEL_GRID = ("lgbm", "xgb", "catboost", "rf", "logreg")
NN_MODELS = ("lstm", "gru", "alstm")

_G: dict = {}


def _log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _balanced_weights(y_enc: np.ndarray) -> np.ndarray:
    counts = np.bincount(y_enc, minlength=3).astype(float)
    w = np.where(counts > 0, len(y_enc) / (3.0 * np.maximum(counts, 1.0)), 0.0)
    return w[y_enc]


def _proba_to_m(proba: np.ndarray, classes: list, index: pd.Index) -> pd.Series:
    cls = [int(c) for c in np.ravel(classes)]
    return pd.Series(proba[:, cls.index(2)] - proba[:, cls.index(0)], index=index)


def _safe_m(predict_proba, classes: list, X: pd.DataFrame) -> pd.Series:
    """Empty-input-safe m readout (xgboost breaks on 0-row predict)."""
    if len(X) == 0:
        return pd.Series(dtype=float)
    return _proba_to_m(predict_proba(X.values), classes, X.index)


def _impute_cols(X_tr: pd.DataFrame, frames: list[pd.DataFrame]
                 ) -> list[pd.DataFrame]:
    """Median-impute by train medians; all-NaN train columns -> 0."""
    med = X_tr.median(axis=0).fillna(0.0)
    return [f.fillna(med).fillna(0.0) for f in frames]


def _fit_score(model: str, X_tr: pd.DataFrame, y_tr: pd.Series,
               X_val: pd.DataFrame, y_val: pd.Series,
               X_out: pd.DataFrame, lgb_params: dict, seed: int
               ) -> tuple[pd.Series, pd.Series]:
    """Fit one window, return (m_out, m_val); m = p_up - p_down."""
    nan_out = pd.Series(np.nan, index=X_out.index)
    if len(X_tr) == 0 or y_tr.nunique() < 3:
        return nan_out, pd.Series(dtype=float)
    y_tr_enc = (y_tr.values + 1.0).astype(int)
    y_val_enc = (y_val.values + 1.0).astype(int)
    w_tr = _balanced_weights(y_tr_enc)
    valid_ok = len(X_val) >= 10 and y_val.nunique() >= 2

    if model == "lgbm":
        booster = lgb_fit_window(X_tr, y_tr, X_val, y_val, lgb_params, seed=seed)
        return lgb_score(booster, X_out), lgb_score(booster, X_val).dropna()

    if model == "xgb":
        import xgboost as xgb
        kw = dict(objective="multi:softprob", num_class=3, n_estimators=400,
                  learning_rate=0.05, max_depth=4, min_child_weight=20,
                  subsample=0.9, colsample_bytree=0.6, reg_lambda=1.0,
                  tree_method="hist", n_jobs=1, random_state=seed,
                  verbosity=0)
        if valid_ok:
            clf = xgb.XGBClassifier(early_stopping_rounds=50, **kw)
            clf.fit(X_tr.values, y_tr_enc, sample_weight=w_tr,
                    eval_set=[(X_val.values, y_val_enc)],
                    sample_weight_eval_set=[_balanced_weights(y_val_enc)],
                    verbose=False)
        else:
            kw["n_estimators"] = 200
            clf = xgb.XGBClassifier(**kw)
            clf.fit(X_tr.values, y_tr_enc, sample_weight=w_tr)
        m_out = _safe_m(clf.predict_proba, [0, 1, 2], X_out)
        m_val = _safe_m(clf.predict_proba, [0, 1, 2], X_val)
    elif model == "catboost":
        from catboost import CatBoostClassifier
        kw = dict(loss_function="MultiClass", learning_rate=0.05, depth=4,
                  l2_leaf_reg=3.0, random_seed=seed, thread_count=1,
                  allow_writing_files=False, verbose=False,
                  bootstrap_type="Bernoulli", subsample=0.9)
        if valid_ok:
            clf = CatBoostClassifier(iterations=400, od_type="Iter",
                                     od_wait=50, **kw)
            clf.fit(X_tr.values, y_tr_enc, sample_weight=w_tr,
                    eval_set=(X_val.values, y_val_enc), use_best_model=True)
        else:
            clf = CatBoostClassifier(iterations=200, **kw)
            clf.fit(X_tr.values, y_tr_enc, sample_weight=w_tr)
        m_out = _safe_m(clf.predict_proba, clf.classes_, X_out)
        m_val = _safe_m(clf.predict_proba, clf.classes_, X_val)
    elif model == "rf":
        from sklearn.ensemble import RandomForestClassifier
        Xt, Xv, Xo = _impute_cols(X_tr, [X_tr, X_val, X_out])
        clf = RandomForestClassifier(n_estimators=300, min_samples_leaf=20,
                                     max_features=0.3,
                                     class_weight="balanced_subsample",
                                     n_jobs=1, random_state=seed)
        clf.fit(Xt.values, y_tr_enc)
        m_out = _safe_m(clf.predict_proba, clf.classes_, Xo).set_axis(X_out.index)
        m_val = (_safe_m(clf.predict_proba, clf.classes_, Xv)
                 .set_axis(X_val.index) if len(Xv) else pd.Series(dtype=float))
    elif model == "logreg":
        from sklearn.linear_model import LogisticRegression
        from sklearn.preprocessing import StandardScaler
        Xt, Xv, Xo = _impute_cols(X_tr, [X_tr, X_val, X_out])
        scaler = StandardScaler().fit(Xt.values)
        clf = LogisticRegression(C=1.0, max_iter=1000,
                                 class_weight="balanced")
        clf.fit(scaler.transform(Xt.values), y_tr_enc)
        _pp = lambda v: clf.predict_proba(scaler.transform(v))
        m_out = _safe_m(_pp, clf.classes_, Xo).set_axis(X_out.index)
        m_val = (_safe_m(_pp, clf.classes_, Xv).set_axis(X_val.index)
                 if len(Xv) else pd.Series(dtype=float))
    else:
        raise ValueError(model)

    m_out[X_out.isna().all(axis=1)] = np.nan
    return m_out, m_val.dropna()


def _walkforward(model: str, X: pd.DataFrame, fwd: pd.Series,
                 windows: list[Window], params: dict, min_train: int,
                 seed: int) -> pd.DataFrame:
    band_q = float(params.get("band_q", 0.30))
    q_sig = float(params.get("q_sig", 0.0))
    parts = []
    for w in windows:
        usable = (fwd.reindex(w.train_dates).notna()
                  & X.reindex(w.train_dates).notna().any(axis=1))
        if int(usable.sum()) < min_train:
            continue
        y, theta = make_labels(fwd, w.train_dates, band_q)
        X_tr, y_tr = _usable(X, y, w.inner_train_dates)
        X_val, y_val = _usable(X, y, w.inner_val_dates)
        X_out = X.reindex(w.trade_dates)
        if model in NN_MODELS:
            from ts_alpha.nn_model import fit_nn_window, score_nn
            fitted = fit_nn_window(model, X, X_tr.index, y_tr,
                                   X_val.index, y_val, seed=seed)
            m = score_nn(fitted, X, w.trade_dates)
            m_val = score_nn(fitted, X, X_val.index).dropna()
        else:
            m, m_val = _fit_score(model, X_tr, y_tr, X_val, y_val, X_out,
                                  params, seed)
        thr = (float(np.quantile(np.abs(m_val.values), q_sig))
               if len(m_val) else float("inf"))
        s = signal_from_m(m, thr)
        parts.append(pd.DataFrame({"m": m, "s": s, "thr": thr, "theta": theta,
                                   "quarter": w.quarter}))
    if not parts:
        return pd.DataFrame(columns=["m", "s", "thr", "theta", "quarter"])
    return pd.concat(parts).sort_index()


def _min_train(train_bars: int) -> int:
    return min(CFG.min_train_bars, max(150, train_bars - 26))


def _cell_dir(model: str, wname: str, seed_tag: int) -> str:
    return (f"{model}_{wname}" if seed_tag == 0
            else f"{model}_{wname}_s{seed_tag}")


def _task(job: tuple[str, str, str]) -> str:
    model, wname, sid = job
    seed_tag = int(_G.get("seed_tag", 0))
    out = (_G["out_root"] / _cell_dir(model, wname, seed_tag)
           / f"signals_{sid}.parquet")
    if out.exists():
        return f"skip {model}/{wname}/{sid}"
    # xgboost/catboost reject inf; NaN means "missing" for every model here
    X = stock_frame(_G["features"], sid).replace([np.inf, -np.inf], np.nan)
    fwd = _G["ret_wide"][sid].shift(-2)
    params = load_params(_G["tuning_dir"], sid, _G["pooled"])
    df = _walkforward(model, X, fwd, _G["windows"][wname], params,
                      _min_train(WINDOW_GRID[wname]), CFG.seed + seed_tag)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out)
    return f"done {model}/{wname}/{sid} ({len(df)} rows)"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["run", "report", "all"])
    ap.add_argument("--out", default=str(ROOT / "experiments" / "ts_alpha_bench"))
    ap.add_argument("--baseline", default=str(BASELINE_RUN),
                    help="run dir with features/, ranking/, tuning/ to reuse")
    ap.add_argument("--procs", type=int, default=12)
    ap.add_argument("--models", default=",".join(MODEL_GRID))
    ap.add_argument("--windows", default=",".join(WINDOW_GRID))
    ap.add_argument("--stocks", default="")
    ap.add_argument("--seed-tag", type=int, default=0,
                    help="seed offset for NN seed-variance runs; output "
                         "dirs get an _s<tag> suffix (0 = canonical run)")
    ap.add_argument("--flip", action="store_true",
                    help="стадия report: перевернуть знак сигнала (s=-s) при чтении "
                         "ячеек; сигналы на диске не меняются. Применять с --out на "
                         "каталог с симлинками ячеек, чтобы не переписать оригинал")
    args = ap.parse_args()

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    base = RunPaths(Path(args.baseline))
    models = [m for m in args.models.split(",") if m]
    wnames = [w for w in args.windows.split(",") if w]
    stocks = [s for s in args.stocks.split(",") if s] or None

    panel = load_panel("train_val_test", include_warmup=False)
    ret_wide = panel["ret"].unstack("secid")

    from foundation.universe import liquid_mask
    mask = liquid_mask(panel)
    enough = mask.sum(axis=0) >= (CFG.min_train_bars + CFG.inner_val_bars)
    secids = stocks or sorted(mask.columns[enough])

    if args.stage in ("run", "all"):
        top = json.loads((base.ranking / "top100.json").read_text())["seeds"]
        pooled = json.loads((base.tuning / "pooled_params.json").read_text())
        windows = {}
        for wname in wnames:
            cfg2 = replace(CFG, train_bars=WINDOW_GRID[wname],
                           min_train_bars=_min_train(WINDOW_GRID[wname]))
            windows[wname] = quarter_windows(ret_wide.index, cfg2)
        _G.update(features=load_features(base.features, top),
                  ret_wide=ret_wide, windows=windows, pooled=pooled,
                  tuning_dir=base.tuning, out_root=out_root,
                  seed_tag=args.seed_tag)
        jobs = [(m, w, s) for m in models for w in wnames for s in secids]
        jobs = [j for j in jobs
                if not (out_root / _cell_dir(j[0], j[1], args.seed_tag)
                        / f"signals_{j[2]}.parquet").exists()]
        _log(f"run: {len(jobs)} jobs "
             f"({len(models)} models x {len(wnames)} windows x {len(secids)} stocks)")
        meta_path = out_root / "bench_meta.json"
        meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
        meta.setdefault("windows", {}).update(
            {w: WINDOW_GRID[w] for w in wnames})
        meta["models"] = sorted(set(meta.get("models", [])) | set(models))
        meta.update(baseline=str(base.root), n_stocks=len(secids),
                    note="band_q/q_sig per stock from baseline tuning; "
                         "lgbm uses tuned HPs, other models fixed HPs; "
                         "nn models (lstm/gru/alstm) fixed HPs, lookback 20",
                    last_argv=sys.argv[1:])
        meta_path.write_text(json.dumps(meta, indent=1))
        t0 = time.time()
        done = 0
        if args.procs <= 1:
            for j in jobs:
                _task(j)
                done += 1
                if done % 20 == 0:
                    _log(f"run: {done}/{len(jobs)}")
        else:
            with ProcessPoolExecutor(max_workers=args.procs) as ex:
                for _msg in ex.map(_task, jobs, chunksize=1):
                    done += 1
                    if done % 20 == 0:
                        _log(f"run: {done}/{len(jobs)} "
                             f"({(time.time() - t0) / 60:.0f} min)")
        _log(f"run: all {len(jobs)} jobs done in {(time.time() - t0) / 60:.1f} min")

    if args.stage in ("report", "all"):
        rows = []
        for m in models:
            for wname in wnames:
                d = out_root / f"{m}_{wname}"
                for sid in secids:
                    f = d / f"signals_{sid}.parquet"
                    if not f.exists():
                        continue
                    sig = pd.read_parquet(f)
                    ret = ret_wide[sid]
                    s = (sig["s"].reindex(ret.index).fillna(0.0) if len(sig)
                         else pd.Series(0.0, index=ret.index))
                    if args.flip:
                        # переворот на уровне прогноза: thr это квантиль |m|,
                        # нейтральная зона инвариантна, меняются только метки +-1
                        s = -s
                    pnl = mode_a_stream(s, ret, CFG.fee)
                    for which, card in slice_cards(pnl, s, ret).items():
                        rows.append({"model": m, "window": wname, "secid": sid,
                                     "slice": which} | card)
        df = pd.DataFrame(rows)
        # у акции без единого сигнала в срезе риск-метрики не определены;
        # sharpe_from_returns ставит туда сентинель -10, он не должен
        # попадать в медианы
        flat = df["active_days"] == 0
        df.loc[flat, ["sharpe_raw", "sharpe", "sortino", "calmar",
                      "cagr"]] = np.nan
        for side in ("long", "short"):
            df[f"fdr_reject_{side}"] = False
            for (m, wname, which), grp in df.groupby(["model", "window", "slice"]):
                fdr = bh_fdr(grp.set_index("secid")[f"p50_{side}"])
                if fdr.empty:
                    continue
                df.loc[grp.index, f"fdr_reject_{side}"] = \
                    fdr["reject"].fillna(False).values
        df.to_csv(out_root / "bench_metrics.csv", index=False)
        _write_summary(df, out_root)
        _log("report: bench_metrics.csv + summary.md written")


def _write_summary(df: pd.DataFrame, out_root: Path) -> None:
    lines = ["# ts_alpha model x window bench (mode A)\n"]
    for which in SLICES:
        sub = df[df["slice"] == which]
        if sub.empty:
            continue
        g = sub.groupby(["model", "window"])
        tab = pd.DataFrame({
            "acc_long_med": g["acc_long"].median(),
            "acc_short_med": g["acc_short"].median(),
            "share_acc_long>50": g["acc_long"].apply(lambda x: (x > 0.5).mean()),
            "sharpe_raw_med": g["sharpe_raw"].median(),
            "net_pnl_med": g["net_pnl"].median(),
            "sharpe_raw>0": g["sharpe_raw"].apply(lambda x: (x > 0).mean()),
            "fdr_long": g["fdr_reject_long"].sum(),
            "fdr_short": g["fdr_reject_short"].sum(),
            "n": g.size(),
        }).round(3)
        lines.append(f"\n## slice: {which}\n")
        lines.append("```\n" + tab.to_string() + "\n```")
        lines.append("")
    (out_root / "summary.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
