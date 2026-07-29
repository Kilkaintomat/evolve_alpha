#!/usr/bin/env python
"""Гипотеза 5 серии 2026-07-29: мета-лейблинг поверх кросс-секционной книги.

Идея (Lopez de Prado, Advances in Financial ML, гл. 3): первичная модель
(кросс-секционная книга с доказанным ранжирующим скиллом) решает, ЧТО и КУДА
торговать; вторичный классификатор решает, БРАТЬ ли сделку, предсказывая
вероятность её прибыльности после издержек. Здесь:

  книга B1': дневной ic-blend рангов 16 допущенных факторов exp_15
    (equal-weight среднее кросс-секционных рангов), top-K=10 равновзвешенно,
    гистерезис drop-1 (держим имя, пока ранг <= K+1), T+1 исполнение
    (решение на закрытии t, позиция зарабатывает с бара t+2), комиссия 3 бп
    на сторону. Упрощение против tz_sim задокументировано: без RUONIA, без
    порога минимального трейда, равные веса.
  эпизод: непрерывный период удержания имени; label = чистый pnl эпизода
    (сумма дневных вкладов минус 2 комиссии) > 0.
  мета-модель: LGBM (бинарная), обучение walk-forward по кварталам на
    эпизодах, ЗАКРЫТЫХ до начала квартала (эмбарго 2 бара), признаки на
    дату решения о входе: 36 TS-native признаков + ранг имени в книге +
    размах скора. Фильтр: не брать вход с p ниже квантиля q_keep
    вероятностей обучающей выборки; слот остаётся в кэше.
  оценка: дневной pnl книги с фильтром и без, срезы full/val/test,
    Sharpe/CAGR/MDD/оборот + DM-тест разности потоков.

Стадии: book, meta, report (идемпотентно, артефакты в experiments/ts_alpha_meta).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.panel_loader import load_panel                       # noqa: E402
from foundation.universe import liquid_mask                          # noqa: E402
from ts_alpha.features import compute_seed_factor                    # noqa: E402
from ts_alpha.metrics import SLICES, slice_mask, stream_metrics      # noqa: E402

EXP15 = ROOT / "experiments" / "exp_15"
TSN = ROOT / "experiments" / "ts_alpha_tsnative" / "features"
OUT = ROOT / "experiments" / "ts_alpha_meta"

TOP_K = 10
FEE = 3e-4
EMBARGO = 2
Q_KEEP = 0.3          # отсекаем нижние 30% вероятностей обучающей выборки
MIN_TRAIN_EPISODES = 120
SEED = 20260729


def _log(msg: str) -> None:
    import time
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ------------------------------------------------------------------ book
def build_scores(panel: pd.DataFrame) -> pd.DataFrame:
    """ic-blend: среднее кросс-секционных рангов допущенных факторов exp_15."""
    sel = json.loads((EXP15 / "selection_no_cluster.json").read_text())
    ranks = []
    for fid in sel["admitted"]:
        fpath = EXP15 / "selected" / fid / "factor.py"
        F = compute_seed_factor(fpath, panel)
        ranks.append(F.rank(axis=1, pct=True))
    return pd.concat(ranks).groupby(level=0).mean()


def build_book(scores: pd.DataFrame, panel: pd.DataFrame
               ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Дневные веса top-K с гистерезисом drop-1; веса решения на дату t."""
    mask = liquid_mask(panel).reindex_like(scores).fillna(False)
    sc = scores.where(mask)
    rank_desc = sc.rank(axis=1, ascending=False)
    dates = sc.index
    held: set[str] = set()
    w = pd.DataFrame(0.0, index=dates, columns=sc.columns)
    for t in dates:
        r = rank_desc.loc[t].dropna()
        if len(r) < TOP_K:
            held = set()
            continue
        keep = {n for n in held if r.get(n, np.inf) <= TOP_K + 1}
        for n in r.sort_values().index:
            if len(keep) >= TOP_K:
                break
            keep.add(n)
        held = keep
        w.loc[t, list(held)] = 1.0 / TOP_K
    return w, rank_desc


def book_pnl(w: pd.DataFrame, ret_wide: pd.DataFrame) -> pd.Series:
    """pnl_t = sum_i w_{i,t-2} ret_{i,t} - fee * оборот ног (T+1 fill)."""
    w_eff = w.shift(2).fillna(0.0)
    pnl_gross = (w_eff * ret_wide.reindex_like(w_eff)).sum(axis=1)
    turnover = (w.shift(1).fillna(0.0) - w.shift(2).fillna(0.0)).abs().sum(axis=1)
    return pnl_gross - FEE * turnover


def episodes_from_weights(w: pd.DataFrame, ret_wide: pd.DataFrame
                          ) -> pd.DataFrame:
    """Эпизоды удержания: вход/выход/чистый pnl на единицу веса."""
    rows = []
    ret = ret_wide.reindex_like(w)
    for sid in w.columns:
        held = (w[sid] > 0).values
        if not held.any():
            continue
        idx = w.index
        starts = np.where(held & ~np.roll(held, 1))[0]
        ends = np.where(held & ~np.roll(held, -1))[0]
        if held[0]:
            starts = np.insert(starts, 0, 0) if 0 not in starts else starts
        if held[-1]:
            ends = np.append(ends, len(held) - 1) \
                if (len(held) - 1) not in ends else ends
        for s0, e0 in zip(starts, ends):
            # вклад эпизода: бары s0+2 .. e0+2 (T+1 fill, заработок с t+2)
            lo, hi = s0 + 2, min(e0 + 2, len(idx) - 1)
            if hi <= lo:
                continue
            r = ret[sid].iloc[lo:hi + 1].fillna(0.0)
            gross = float(r.sum())
            net = gross - 2.0 * FEE
            rows.append({"secid": sid, "entry": idx[s0], "exit": idx[e0],
                         "exit_earn": idx[hi], "bars": int(e0 - s0 + 1),
                         "gross": gross, "net": net,
                         "label": int(net > 0)})
    return pd.DataFrame(rows).sort_values("entry").reset_index(drop=True)


# ------------------------------------------------------------------ meta
def load_tsn_features(index: pd.Index, columns: pd.Index
                      ) -> dict[str, pd.DataFrame]:
    feats = {}
    for f in sorted(TSN.glob("tsn_*.parquet")):
        feats[f.stem] = (pd.read_parquet(f)
                         .reindex(index=index, columns=columns))
    return feats


def episode_features(ep: pd.DataFrame, feats: dict[str, pd.DataFrame],
                     rank_desc: pd.DataFrame) -> pd.DataFrame:
    cols = {}
    for name, F in feats.items():
        cols[name] = [float(F.at[r.entry, r.secid])
                      if r.secid in F.columns else np.nan
                      for r in ep.itertuples()]
    cols["book_rank"] = [float(rank_desc.at[r.entry, r.secid])
                         for r in ep.itertuples()]
    cols["bars_hint"] = 0.0     # платежеспособный столбец-плейсхолдер не нужен
    X = pd.DataFrame(cols, index=ep.index).drop(columns=["bars_hint"])
    return X


def walkforward_meta(ep: pd.DataFrame, X: pd.DataFrame) -> pd.DataFrame:
    """Кварталами: обучение на эпизодах, закрытых до квартала, скор входов."""
    import lightgbm as lgb
    ep = ep.copy()
    ep["p"] = np.nan
    ep["keep"] = True
    quarters = pd.PeriodIndex(ep["entry"], freq="Q")
    for q in sorted(quarters.unique()):
        in_q = quarters == q
        q_start = ep.loc[in_q, "entry"].min()
        train = ep["exit_earn"] < q_start - pd.tseries.offsets.BDay(EMBARGO)
        if train.sum() < MIN_TRAIN_EPISODES:
            continue
        Xt, yt = X[train.values], ep.loc[train, "label"]
        if yt.nunique() < 2:
            continue
        clf = lgb.LGBMClassifier(
            n_estimators=200, num_leaves=7, min_child_samples=30,
            learning_rate=0.05, reg_lambda=5.0, subsample=0.9,
            subsample_freq=1, colsample_bytree=0.6, random_state=SEED,
            n_jobs=1, verbosity=-1)
        clf.fit(Xt.values, yt.values)
        p_train = clf.predict_proba(Xt.values)[:, 1]
        thr = float(np.quantile(p_train, Q_KEEP))
        p_q = clf.predict_proba(X[in_q].values)[:, 1]
        ep.loc[in_q, "p"] = p_q
        ep.loc[in_q, "keep"] = p_q >= thr
    return ep


def filtered_book_pnl(w: pd.DataFrame, ep: pd.DataFrame,
                      ret_wide: pd.DataFrame) -> pd.Series:
    """Обнуляем вес имени на весь эпизод, если мета-модель сказала skip."""
    w2 = w.copy()
    for r in ep[~ep["keep"]].itertuples():
        w2.loc[r.entry:r.exit, r.secid] = 0.0
    return book_pnl(w2, ret_wide)


# ------------------------------------------------------------------ report
def dm_stat(d: np.ndarray, hac_lag: int = 1) -> float:
    d = d[np.isfinite(d)]
    n = len(d)
    if n < 30:
        return float("nan")
    dbar = d.mean()
    var = float(((d - dbar) ** 2).mean())
    for k in range(1, hac_lag + 1):
        gk = float(((d[k:] - dbar) * (d[:-k] - dbar)).mean())
        var += 2.0 * (1.0 - k / (hac_lag + 1)) * gk
    return float(dbar / np.sqrt(var / n)) if var > 0 else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stages", nargs="*", default=["book", "meta", "report"])
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    panel = load_panel("train_val_test", include_warmup=True)
    ret_wide = panel["ret"].unstack("secid")

    if "book" in args.stages and not (OUT / "weights.parquet").exists():
        _log("book: scores (16 факторов exp_15)")
        scores = build_scores(panel)
        _log("book: weights top-10 drop-1")
        w, rank_desc = build_book(scores, panel)
        w.astype("float32").to_parquet(OUT / "weights.parquet")
        rank_desc.astype("float32").to_parquet(OUT / "rank_desc.parquet")
        _log("book: episodes")
        ep = episodes_from_weights(w, ret_wide)
        ep.to_parquet(OUT / "episodes.parquet")
        _log(f"book: {len(ep)} эпизодов, "
             f"hit-rate {ep['label'].mean():.3f}")

    if "meta" in args.stages:
        w = pd.read_parquet(OUT / "weights.parquet")
        rank_desc = pd.read_parquet(OUT / "rank_desc.parquet")
        ep = pd.read_parquet(OUT / "episodes.parquet")
        _log("meta: признаки эпизодов")
        feats = load_tsn_features(w.index, w.columns)
        X = episode_features(ep, feats, rank_desc)
        X.to_parquet(OUT / "episode_features.parquet")
        _log("meta: walk-forward LGBM")
        ep2 = walkforward_meta(ep, X)
        ep2.to_parquet(OUT / "episodes_scored.parquet")
        scored = ep2["p"].notna()
        _log(f"meta: скорено {int(scored.sum())}/{len(ep2)} эпизодов, "
             f"skip {int((~ep2['keep']).sum())}")

    if "report" in args.stages:
        w = pd.read_parquet(OUT / "weights.parquet")
        ep2 = pd.read_parquet(OUT / "episodes_scored.parquet")
        base = book_pnl(w, ret_wide)
        filt = filtered_book_pnl(w, ep2, ret_wide)
        rows = []
        for which in SLICES:
            m = slice_mask(base.index, which).values
            for name, pnl in (("base", base[m]), ("meta", filt[m])):
                card = stream_metrics(pnl, None)
                rows.append({"variant": name, "slice": which} |
                            {k: card[k] for k in
                             ("net_pnl", "cagr", "sharpe_raw", "max_drawdown",
                              "active_frac")})
            rows.append({"variant": "dm_meta_vs_base", "slice": which,
                         "net_pnl": np.nan, "cagr": np.nan,
                         "sharpe_raw": dm_stat((filt[m] - base[m]).values),
                         "max_drawdown": np.nan, "active_frac": np.nan})
        rep = pd.DataFrame(rows)
        rep.round(4).to_csv(OUT / "meta_report.csv", index=False)
        # точность мета-модели на скоренных эпизодах по срезам
        acc_rows = []
        scored = ep2[ep2["p"].notna()].copy()
        for which in SLICES:
            sm = slice_mask(pd.DatetimeIndex(scored["entry"]), which).values
            sub = scored[sm]
            if len(sub) < 20:
                continue
            top = sub[sub["p"] >= sub["p"].median()]
            bot = sub[sub["p"] < sub["p"].median()]
            acc_rows.append({
                "slice": which, "n": len(sub),
                "auc_proxy_hit_top": top["label"].mean(),
                "hit_bot": bot["label"].mean(),
                "mean_net_top": top["net"].mean(),
                "mean_net_bot": bot["net"].mean(),
                "kept_frac": sub["keep"].mean()})
        pd.DataFrame(acc_rows).round(4).to_csv(OUT / "meta_calibration.csv",
                                               index=False)
        print(rep.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
