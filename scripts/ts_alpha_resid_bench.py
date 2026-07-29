#!/usr/bin/env python
"""ts_alpha: цель предсказания и представление признаков (v4).

Структурная гипотеза: кросс-секционные факторы по построению несут
информацию об ОТНОСИТЕЛЬНОЙ доходности (остатке после снятия рыночной
беты), а не об абсолютном движении акции, в котором доминирует рыночная
компонента. Тогда переход «ранжирующие признаки -> per-stock сигнал»
должен предсказывать резидуальную доходность и торговаться с хеджем беты,
а признаки должны быть откалиброваны либо вдоль времени имени (tsnorm),
либо внутри даты (csrank), а не сырыми уровнями.

Сетка: цель {abs: абсолютная доходность, resid: бета-резидуал c хеджем}
x признаки {raw, tsnorm: скользящий z-score 252 бара по истории имени,
csrank: центрированный кросс-секционный ранг внутри даты, market: raw +
рыночные колонки (моментумы и вола индекса, бета имени)}.
Модель lgbm, окно 504, горизонт 1, band_q/q_sig и ГП из тюнинга --baseline
(v3_tsic). Издержки: акция 3 бп с оборота позиции; хедж 1 бп с оборота
хедж-ноги |Δ(pos * beta)|.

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
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from factor_research.ic_metrics import residualize_returns, shrunk_beta  # noqa: E402
from foundation.market_series import market_return, ruonia_daily_rate    # noqa: E402
from foundation.panel_loader import load_panel                           # noqa: E402
from ts_alpha.config import DEFAULT_CONFIG, RunPaths                     # noqa: E402
from ts_alpha.dataset import make_labels, quarter_windows                # noqa: E402
from ts_alpha.exec_modes import mode_a_stream                            # noqa: E402
from ts_alpha.features import load_features, stock_frame                 # noqa: E402
from ts_alpha.metrics import SLICES, bh_fdr, slice_mask, stream_metrics  # noqa: E402
from ts_alpha.model import fit_window, score                             # noqa: E402
from ts_alpha.signals import _usable, signal_from_m                      # noqa: E402
from ts_alpha.tune import load_params                                    # noqa: E402

CFG = DEFAULT_CONFIG
TARGETS = ("abs", "resid")
FEATS = ("raw", "tsnorm", "csrank", "market")
HEDGE_FEE = 1e-4

_G: dict = {}


def _log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def transform_features(features: dict[str, pd.DataFrame], how: str
                       ) -> dict[str, pd.DataFrame]:
    if how in ("raw", "market"):
        return features
    out = {}
    for k, F in features.items():
        if how == "tsnorm":
            mu = F.rolling(252, min_periods=63).mean()
            sd = F.rolling(252, min_periods=63).std()
            out[k] = (F - mu) / sd.where(sd > 0)
        elif how == "csrank":
            out[k] = F.rank(axis=1, pct=True) - 0.5
        else:
            raise ValueError(how)
    return out


def market_cols(index: pd.Index, m: pd.Series) -> pd.DataFrame:
    m = m.reindex(index).astype(float)
    return pd.DataFrame({
        "mkt_1": m,
        "mkt_5": m.rolling(5).sum(),
        "mkt_21": m.rolling(21).sum(),
        "mkt_63": m.rolling(63).sum(),
        "mkt_vol21": m.rolling(21).std(),
    }, index=index)


def hedged_stream(s: pd.Series, resid: pd.Series, beta: pd.Series,
                  fee: float, hedge_fee: float) -> pd.Series:
    """pos_t = s_{t-2}; pnl = pos * resid_t - издержки обеих ног."""
    s = s.reindex(resid.index).fillna(0.0)
    pos = s.shift(2).fillna(0.0)
    dpos = (s.shift(1).fillna(0.0) - pos).abs()
    hedge_notional = (pos * beta.reindex(resid.index)).fillna(0.0)
    dhedge = hedge_notional.diff().abs().shift(-1).fillna(0.0)
    return pos * resid.fillna(0.0) - fee * dpos - hedge_fee * dhedge


def _walkforward(X: pd.DataFrame, fwd: pd.Series, windows, params: dict,
                 seed: int) -> pd.DataFrame:
    band_q = float(params.get("band_q", 0.30))
    q_sig = float(params.get("q_sig", 0.0))
    parts = []
    for w in windows:
        usable = (fwd.reindex(w.train_dates).notna()
                  & X.reindex(w.train_dates).notna().any(axis=1))
        if int(usable.sum()) < CFG.min_train_bars:
            continue
        y, theta = make_labels(fwd, w.train_dates, band_q)
        X_tr, y_tr = _usable(X, y, w.inner_train_dates)
        X_val, y_val = _usable(X, y, w.inner_val_dates)
        booster = fit_window(X_tr, y_tr, X_val, y_val, params, seed=seed)
        m = score(booster, X.reindex(w.trade_dates))
        m_val = score(booster, X_val).dropna()
        thr = (float(np.quantile(np.abs(m_val.values), q_sig))
               if len(m_val) else float("inf"))
        s = signal_from_m(m, thr)
        parts.append(pd.DataFrame({"m": m, "s": s, "thr": thr, "theta": theta,
                                   "quarter": w.quarter}))
    if not parts:
        return pd.DataFrame(columns=["m", "s", "thr", "theta", "quarter"])
    return pd.concat(parts).sort_index()


def _task(job: tuple[str, str, str]) -> str:
    target, feat, sid = job
    out = _G["out_root"] / f"{target}_{feat}" / f"signals_{sid}.parquet"
    if out.exists():
        return "skip"
    X = stock_frame(_G["feats"][feat], sid).replace([np.inf, -np.inf], np.nan)
    if feat == "market":
        extra = _G["mkt_cols"].copy()
        extra["beta"] = _G["beta"][sid]
        X = X.join(extra)
    base = _G["ret_wide"][sid] if target == "abs" else _G["resid"][sid]
    fwd = base.shift(-2)
    params = load_params(_G["tuning_dir"], sid, _G["pooled"])
    df = _walkforward(X, fwd, _G["windows"], params, CFG.seed)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out)
    return "done"


def _accuracy(s: pd.Series, fwd: pd.Series) -> dict:
    known = fwd.reindex(s.index).notna()
    out: dict[str, float] = {"n_signals": int((s != 0).sum())}
    for side, mask, good in (("long", (s > 0) & known, fwd > 0),
                             ("short", (s < 0) & known, fwd < 0)):
        n = int(mask.sum())
        k = int((good.reindex(s.index).fillna(False) & mask).sum())
        out[f"n_{side}"] = n
        out[f"acc_{side}"] = k / n if n else float("nan")
        out[f"p50_{side}"] = (float(binomtest(k, n, 0.5).pvalue)
                              if n else float("nan"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["run", "report", "all"])
    ap.add_argument("--out", default=str(ROOT / "experiments" / "ts_alpha_v4_resid"))
    ap.add_argument("--baseline",
                    default=str(ROOT / "experiments" / "ts_alpha_v3_tsic"))
    ap.add_argument("--procs", type=int, default=10)
    ap.add_argument("--stocks", default="")
    args = ap.parse_args()

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    base = RunPaths(Path(args.baseline))
    stocks = [s for s in args.stocks.split(",") if s] or None

    panel = load_panel("train_val_test", include_warmup=False)
    ret_wide = panel["ret"].unstack("secid")
    mkt = market_return(panel)
    resid = residualize_returns(ret_wide, mkt,
                                window_bars=CFG.beta_window_bars)
    beta = shrunk_beta(ret_wide, mkt,
                       window_bars=CFG.beta_window_bars).shift(1)
    from foundation.universe import liquid_mask
    mask = liquid_mask(panel)
    enough = mask.sum(axis=0) >= (CFG.min_train_bars + CFG.inner_val_bars)
    secids = stocks or sorted(mask.columns[enough])

    if args.stage in ("run", "all"):
        top = json.loads((base.ranking / "top100.json").read_text())["seeds"]
        pooled = json.loads((base.tuning / "pooled_params.json").read_text())
        raw = load_features(base.features, top)
        feats = {"raw": raw, "market": raw,
                 "tsnorm": transform_features(raw, "tsnorm"),
                 "csrank": transform_features(raw, "csrank")}
        _G.update(feats=feats, ret_wide=ret_wide, resid=resid, beta=beta,
                  mkt_cols=market_cols(ret_wide.index, mkt), pooled=pooled,
                  windows=quarter_windows(ret_wide.index, CFG),
                  tuning_dir=base.tuning, out_root=out_root)
        jobs = [(t, f, s) for t in TARGETS for f in FEATS for s in secids
                if not (out_root / f"{t}_{f}" / f"signals_{s}.parquet").exists()]
        _log(f"run: {len(jobs)} jobs ({TARGETS} x {FEATS} x {len(secids)})")
        (out_root / "v4_meta.json").write_text(json.dumps(
            {"baseline": str(base.root), "targets": TARGETS, "feats": FEATS,
             "hedge_fee": HEDGE_FEE, "n_stocks": len(secids),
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
        for t in TARGETS:
            for feat in FEATS:
                d = out_root / f"{t}_{feat}"
                for sid in secids:
                    f = d / f"signals_{sid}.parquet"
                    if not f.exists():
                        continue
                    sig = pd.read_parquet(f)
                    ret = ret_wide[sid]
                    s = (sig["s"].reindex(ret.index).fillna(0.0) if len(sig)
                         else pd.Series(0.0, index=ret.index))
                    if t == "abs":
                        pnl = mode_a_stream(s, ret, CFG.fee)
                        fwd = ret.shift(-2)
                    else:
                        pnl = hedged_stream(s, resid[sid], beta[sid],
                                            CFG.fee, HEDGE_FEE)
                        fwd = resid[sid].shift(-2)
                    for which in SLICES:
                        pm = slice_mask(pnl.index, which)
                        sm = slice_mask(s.index, which)
                        rows.append({"target": t, "feat": feat, "secid": sid,
                                     "slice": which}
                                    | stream_metrics(pnl[pm.values], ruonia)
                                    | _accuracy(s[sm.values], fwd))
        df = pd.DataFrame(rows)
        # акции без сигналов в срезе: риск-метрики не определены,
        # сентинель -10 из sharpe_from_returns не должен попадать в медианы
        _flat = df["active_days"] == 0
        df.loc[_flat, [c for c in ("sharpe_raw", "sharpe", "sortino",
                       "calmar", "cagr") if c in df.columns]] = np.nan
        for side in ("long", "short"):
            df[f"fdr_reject_{side}"] = False
            for _key, grp in df.groupby(["target", "feat", "slice"]):
                fdr = bh_fdr(grp.set_index("secid")[f"p50_{side}"])
                if fdr.empty:
                    continue
                df.loc[grp.index, f"fdr_reject_{side}"] = \
                    fdr["reject"].fillna(False).values
        df.to_csv(out_root / "v4_metrics.csv", index=False)
        lines = ["# ts_alpha v4: target x feature representation\n"]
        for which in SLICES:
            sub = df[df["slice"] == which]
            if sub.empty:
                continue
            g = sub.groupby(["target", "feat"])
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
        _log("report: v4_metrics.csv + summary.md written")


if __name__ == "__main__":
    main()
