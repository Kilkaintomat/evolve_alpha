#!/usr/bin/env python
"""ts_alpha: мета-модель поверх кросс-секционной книги (гипотеза 5).

Постановка. Первичный сигнал даёт композитный кросс-секционный фактор:
для каждого сида кросс-секционный ранг внутри даты, ориентированный знаком
его rank_ic на FIT, усреднённый по топ-K сидов ранжирования FIT. Каждый
день имена из верхних top_n по композиту: кандидаты в лонг, из нижних:
кандидаты в шорт (сделка удерживается H баров, перекрывающиеся доли).

Мета-модель (per-stock LightGBM, walkforward как в контуре) не строит
сигнал, а фильтрует кандидатов: метка мета-обучения y=1, если сделка
кандидата в направлении книги заработала положительный H-барный резидуал,
иначе 0. На торговом квартале сделка исполняется, только если
мета-вероятность выше порога с внутренней валидации (квантиль q_meta).

Сравнение: книга без фильтра против книги с мета-фильтром, оба потока с
издержками 3 бп с оборота позиции. Плюс per-stock точность самой книги.

Стадии: run / report / all, идемпотентно.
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

import lightgbm as lgb                                                # noqa: E402

from factor_research.ic_metrics import residualize_returns            # noqa: E402
from foundation.market_series import market_return, ruonia_daily_rate  # noqa: E402
from foundation.panel_loader import load_panel                        # noqa: E402
from ts_alpha.config import DEFAULT_CONFIG, RunPaths                  # noqa: E402
from ts_alpha.dataset import quarter_windows                          # noqa: E402
from ts_alpha.features import load_features, stock_frame              # noqa: E402
from ts_alpha.metrics import SLICES, bh_fdr, slice_mask, stream_metrics  # noqa: E402
from ts_alpha.tune import load_params                                 # noqa: E402

CFG = DEFAULT_CONFIG
H = 5                     # горизонт удержания сделки книги, баров
TOP_K_SEEDS = 20          # сидов в композите
TOP_N = 10                # имён на сторону
Q_META = 0.5              # порог мета-вероятности: квантиль на inner-val

_G: dict = {}


def _log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def fwd_horizon(ret: pd.Series, h: int) -> pd.Series:
    lg = np.log1p(ret).shift(-2)
    s = lg.rolling(h, min_periods=h).sum().shift(-(h - 1))
    return np.expm1(s)


def composite_signal(features: dict[str, pd.DataFrame],
                     orient: dict[str, float]) -> pd.DataFrame:
    """Средний ориентированный кросс-секционный ранг по топ-K сидам."""
    parts = []
    for k, sgn in orient.items():
        F = features[k]
        parts.append((F.rank(axis=1, pct=True) - 0.5) * sgn)
    comp = sum(parts) / float(len(parts))
    return comp


def book_candidates(comp: pd.DataFrame, top_n: int
                    ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Булевы матрицы кандидатов лонг/шорт на каждую дату."""
    r = comp.rank(axis=1, ascending=False)
    n_valid = comp.notna().sum(axis=1)
    long_m = r.le(top_n).where(comp.notna(), False)
    short_m = r.ge(n_valid.values[:, None] - top_n + 1).where(comp.notna(), False)
    return long_m.fillna(False), short_m.fillna(False)


def _meta_walkforward(sid: str) -> pd.DataFrame:
    """Per-stock мета-модель: P(сделка книги в этом имени заработает)."""
    X = stock_frame(_G["features"], sid).replace([np.inf, -np.inf], np.nan)
    cand = _G["cand_long"][sid].astype(float) - _G["cand_short"][sid].astype(float)
    fwd_res = _G["fwd_resid"][sid]
    # метка: сделка в направлении книги заработала положительный резидуал
    won = (np.sign(fwd_res) * cand > 0).astype(float)
    won[cand == 0] = np.nan
    won[fwd_res.isna()] = np.nan
    params = load_params(_G["tuning_dir"], sid, _G["pooled"])
    base = {"objective": "binary", "metric": "binary_logloss",
            "verbosity": -1, "num_threads": 1, "seed": CFG.seed,
            "deterministic": True, "force_row_wise": True,
            "feature_pre_filter": False}
    base.update({k: v for k, v in params.items()
                 if k in ("num_leaves", "min_data_in_leaf", "learning_rate",
                          "feature_fraction", "lambda_l2")})
    rows = []
    for w in _G["windows"]:
        # обучающие строки: только бары-кандидаты с известным исходом
        y_tr = won.reindex(w.inner_train_dates).dropna()
        y_vl = won.reindex(w.inner_val_dates).dropna()
        X_tr = X.reindex(y_tr.index).dropna(how="all")
        y_tr = y_tr.reindex(X_tr.index)
        X_vl = X.reindex(y_vl.index).dropna(how="all")
        y_vl = y_vl.reindex(X_vl.index)
        trade_cand = cand.reindex(w.trade_dates)
        if len(X_tr) < 40 or y_tr.nunique() < 2:
            # мало сделок в истории: мета пропускает всё (fail-open)
            rows.append(pd.DataFrame({"p": 1.0, "thr": 0.0,
                                      "cand": trade_cand,
                                      "quarter": w.quarter},
                                     index=w.trade_dates))
            continue
        dtr = lgb.Dataset(X_tr.values, label=y_tr.values.astype(int),
                          free_raw_data=True)
        callbacks = [lgb.log_evaluation(0)]
        vsets = []
        if len(X_vl) >= 10 and y_vl.nunique() >= 2:
            vsets = [lgb.Dataset(X_vl.values, label=y_vl.values.astype(int),
                                 reference=dtr)]
            callbacks.append(lgb.early_stopping(50, verbose=False))
        booster = lgb.train(base, dtr, num_boost_round=300,
                            valid_sets=vsets or None, callbacks=callbacks)
        p_tr = pd.Series(booster.predict(X_vl.values), index=X_vl.index) \
            if len(X_vl) else pd.Series(dtype=float)
        thr = float(np.quantile(p_tr.values, Q_META)) if len(p_tr) else 0.5
        X_out = X.reindex(w.trade_dates)
        p = pd.Series(booster.predict(X_out.values), index=w.trade_dates)
        p[X_out.isna().all(axis=1)] = np.nan
        rows.append(pd.DataFrame({"p": p, "thr": thr, "cand": trade_cand,
                                  "quarter": w.quarter}, index=w.trade_dates))
    if not rows:
        return pd.DataFrame(columns=["p", "thr", "cand", "quarter"])
    return pd.concat(rows).sort_index()


def _task(sid: str) -> str:
    out = _G["out_root"] / "meta" / f"meta_{sid}.parquet"
    if out.exists():
        return "skip"
    df = _meta_walkforward(sid)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out)
    return "done"


def overlap_pnl(s: pd.Series, ret: pd.Series, h: int, fee: float) -> pd.Series:
    s = s.reindex(ret.index).fillna(0.0)
    pos = sum(s.shift(j) for j in range(2, h + 2)) / float(h)
    pos = pos.fillna(0.0)
    dpos = pos.diff().abs().shift(-1).fillna(0.0)
    return pos * ret.fillna(0.0) - fee * dpos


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
    ap.add_argument("--out", default=str(ROOT / "experiments" / "ts_alpha_v5_meta"))
    ap.add_argument("--baseline",
                    default=str(ROOT / "experiments" / "ts_alpha_v3_tsic"))
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--stocks", default="")
    args = ap.parse_args()

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    base = RunPaths(Path(args.baseline))
    stocks = [s for s in args.stocks.split(",") if s] or None

    panel = load_panel("train_val_test", include_warmup=False)
    ret_wide = panel["ret"].unstack("secid")
    mkt = market_return(panel)
    resid = residualize_returns(ret_wide, mkt, window_bars=CFG.beta_window_bars)
    fwd_resid = {c: fwd_horizon(resid[c], H) for c in resid.columns}
    from foundation.universe import liquid_mask
    mask = liquid_mask(panel)
    enough = mask.sum(axis=0) >= (CFG.min_train_bars + CFG.inner_val_bars)
    secids = stocks or sorted(mask.columns[enough])

    # композит: топ-K сидов ранжирования v1 (|RankICIR| на FIT), знак rank_ic
    ranks = pd.read_csv(ROOT / "experiments" / "ts_alpha_v1" / "ranking" /
                        "seed_ranks.csv")
    ok = ranks[(ranks.verdict == "valid") & (ranks.coverage >= 0.5)]
    top = ok.sort_values("abs_rank_icir", ascending=False).head(TOP_K_SEEDS)
    orient = {r.seed: float(np.sign(r.rank_ic)) for r in top.itertuples()}

    feats_all = load_features(base.features,
                              json.loads((base.ranking / "top100.json")
                                         .read_text())["seeds"])
    comp_feats = load_features(base.features, [s for s in orient
                                               if s in set(
                                                   p.stem for p in
                                                   base.features.glob("seed_*.parquet"))])
    comp = composite_signal(comp_feats, {k: v for k, v in orient.items()
                                         if k in comp_feats})
    comp = comp.where(mask.reindex_like(comp).fillna(False))
    cand_long, cand_short = book_candidates(comp, TOP_N)

    if args.stage in ("run", "all"):
        pooled = json.loads((base.tuning / "pooled_params.json").read_text())
        windows = quarter_windows(ret_wide.index, replace(CFG, embargo=H + 1))
        _G.update(features=feats_all, ret_wide=ret_wide,
                  fwd_resid=fwd_resid, cand_long=cand_long,
                  cand_short=cand_short, windows=windows, pooled=pooled,
                  tuning_dir=base.tuning, out_root=out_root)
        todo = [s for s in secids
                if not (out_root / "meta" / f"meta_{s}.parquet").exists()]
        _log(f"run: {len(todo)} stocks (H={H}, top{TOP_N}/side, "
             f"композит из {len(orient)} сидов)")
        (out_root / "v5_meta.json").write_text(json.dumps(
            {"H": H, "top_k_seeds": TOP_K_SEEDS, "top_n": TOP_N,
             "q_meta": Q_META, "baseline": str(base.root),
             "argv": sys.argv[1:]}, indent=1))
        t0 = time.time()
        with ProcessPoolExecutor(max_workers=args.procs) as ex:
            for i, _msg in enumerate(ex.map(_task, todo, chunksize=1), 1):
                if i % 10 == 0:
                    _log(f"run: {i}/{len(todo)}")
        _log(f"run: done in {(time.time() - t0) / 60:.1f} min")

    if args.stage in ("report", "all"):
        ruonia = ruonia_daily_rate(panel)
        rows = []
        for sid in secids:
            f = out_root / "meta" / f"meta_{sid}.parquet"
            if not f.exists():
                continue
            mdf = pd.read_parquet(f)
            ret = ret_wide[sid]
            fwd = fwd_resid[sid]
            s_raw = mdf["cand"].reindex(ret.index).fillna(0.0)
            keep = (mdf["p"].isna() | (mdf["p"] >= mdf["thr"]))
            s_meta = s_raw.where(keep.reindex(ret.index).fillna(True), 0.0)
            for name, s in (("book_raw", s_raw), ("book_meta", s_meta)):
                pnl = overlap_pnl(s, ret, H, CFG.fee)
                for which in SLICES:
                    pm = slice_mask(pnl.index, which)
                    sm = slice_mask(s.index, which)
                    rows.append({"variant": name, "secid": sid, "slice": which}
                                | stream_metrics(pnl[pm.values], ruonia)
                                | _accuracy(s[sm.values], fwd, H))
        df = pd.DataFrame(rows)
        for side in ("long", "short"):
            df[f"fdr_reject_{side}"] = False
            for _k, grp in df.groupby(["variant", "slice"]):
                fdr = bh_fdr(grp.set_index("secid")[f"p50_{side}"])
                if fdr.empty:
                    continue
                df.loc[grp.index, f"fdr_reject_{side}"] = \
                    fdr["reject"].fillna(False).values
        df.to_csv(out_root / "v5_metrics.csv", index=False)
        lines = ["# ts_alpha v5: мета-модель поверх книги\n",
                 f"H={H}, top{TOP_N}/side, композит {TOP_K_SEEDS} сидов, "
                 f"q_meta={Q_META}\n"]
        for which in SLICES:
            sub = df[df["slice"] == which]
            if sub.empty:
                continue
            g = sub.groupby("variant")
            tab = pd.DataFrame({
                "acc_long_med": g["acc_long"].median(),
                "acc_short_med": g["acc_short"].median(),
                "sharpe_raw_med": g["sharpe_raw"].median(),
                "net_pnl_med": g["net_pnl"].median(),
                "sharpe_raw>0": g["sharpe_raw"].apply(lambda x: (x > 0).mean()),
                "fdr_long": g["fdr_reject_long"].sum(),
                "fdr_short": g["fdr_reject_short"].sum(),
                "active_med": g["active_frac"].median(),
                "n": g.size(),
            }).round(3)
            lines += [f"\n## slice: {which}\n", "```\n" + tab.to_string() + "\n```", ""]
        (out_root / "summary.md").write_text("\n".join(lines))
        _log("report: v5_metrics.csv + summary.md written")


if __name__ == "__main__":
    main()
