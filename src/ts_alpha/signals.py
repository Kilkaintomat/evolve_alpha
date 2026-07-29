"""Walk-forward signal generation (per-stock and pooled models).

For every quarter window: fit on inner_train, early-stop on inner_val, take
the signal threshold from |m| on inner_val (train-side information only),
then score the trade quarter. HPs are frozen by the caller; only weights are
refit per window. All rows are filtered to (label present AND at least one
feature present); features are universe-masked at cache build time, so an
out-of-universe bar yields m=NaN -> s=0 (forced flat).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import TSAlphaConfig
from .dataset import Window, make_labels
from .features import stock_frame
from .model import fit_window, score


def _usable(X: pd.DataFrame, y: pd.Series, rows: pd.DatetimeIndex
            ) -> tuple[pd.DataFrame, pd.Series]:
    Xr = X.reindex(rows)
    yr = y.reindex(rows)
    ok = yr.notna() & Xr.notna().any(axis=1)
    return Xr[ok], yr[ok]


def fit_predict_window(X: pd.DataFrame, fwd: pd.Series, w: Window,
                       params: dict, *, seed: int
                       ) -> tuple[pd.Series, float, float]:
    """One window for one stock: returns (m over trade dates, thr, theta)."""
    band_q = float(params.get("band_q", 0.30))
    q_sig = float(params.get("q_sig", 0.0))
    y, theta = make_labels(fwd, w.train_dates, band_q)
    X_tr, y_tr = _usable(X, y, w.inner_train_dates)
    X_val, y_val = _usable(X, y, w.inner_val_dates)
    booster = fit_window(X_tr, y_tr, X_val, y_val, params, seed=seed)
    m_trade = score(booster, X.reindex(w.trade_dates))
    if booster is None:
        return m_trade, float("inf"), theta
    m_val = score(booster, X_val).dropna()
    thr = float(np.quantile(np.abs(m_val.values), q_sig)) if len(m_val) else float("inf")
    return m_trade, thr, theta


def signal_from_m(m: pd.Series, thr: float) -> pd.Series:
    s = np.sign(m).where(np.abs(m) >= thr, 0.0)
    return s.fillna(0.0)


def walkforward_stock(X: pd.DataFrame, fwd: pd.Series, windows: list[Window],
                      params: dict, cfg: TSAlphaConfig) -> pd.DataFrame:
    """Full-period walk-forward for one stock; rows = trade dates of all windows."""
    parts = []
    for w in windows:
        usable_rows = (fwd.reindex(w.train_dates).notna()
                       & X.reindex(w.train_dates).notna().any(axis=1))
        if int(usable_rows.sum()) < cfg.min_train_bars:
            continue
        m, thr, theta = fit_predict_window(X, fwd, w, params, seed=cfg.seed)
        s = signal_from_m(m, thr)
        parts.append(pd.DataFrame({"m": m, "s": s, "thr": thr, "theta": theta,
                                   "quarter": w.quarter}))
    if not parts:
        return pd.DataFrame(columns=["m", "s", "thr", "theta", "quarter"])
    return pd.concat(parts).sort_index()


def walkforward_pooled(features: dict[str, pd.DataFrame], ret_wide: pd.DataFrame,
                       windows: list[Window], params: dict, cfg: TSAlphaConfig,
                       secids: list[str]) -> dict[str, pd.DataFrame]:
    """One model per window trained on all stocks' rows; per-stock readout.

    Labels use each stock's own theta (band_q quantile of its |fwd| in the
    train window) so the band scales with per-name volatility; the signal
    threshold is likewise per stock from its inner-val |m| quantile.
    """
    band_q = float(params.get("band_q", 0.30))
    q_sig = float(params.get("q_sig", 0.0))
    fwd_wide = ret_wide.shift(-2)
    frames = {sid: stock_frame(features, sid) for sid in secids}
    out: dict[str, list[pd.DataFrame]] = {sid: [] for sid in secids}

    for w in windows:
        tr_X, tr_y, val_X, val_y = [], [], [], []
        per_stock: dict[str, dict] = {}
        for sid in secids:
            y, theta = make_labels(fwd_wide[sid], w.train_dates, band_q)
            X_tr, y_tr = _usable(frames[sid], y, w.inner_train_dates)
            X_val, y_val = _usable(frames[sid], y, w.inner_val_dates)
            if len(X_tr) < cfg.inner_val_bars:
                continue
            per_stock[sid] = {"theta": theta, "X_val": X_val}
            tr_X.append(X_tr); tr_y.append(y_tr)
            val_X.append(X_val); val_y.append(y_val)
        if not tr_X:
            continue
        X_tr_all = pd.concat(tr_X); y_tr_all = pd.concat(tr_y)
        X_val_all = pd.concat(val_X); y_val_all = pd.concat(val_y)
        booster = fit_window(X_tr_all, y_tr_all, X_val_all, y_val_all,
                             params, seed=cfg.seed)
        for sid, info in per_stock.items():
            m = score(booster, frames[sid].reindex(w.trade_dates))
            if booster is None:
                thr = float("inf")
            else:
                m_val = score(booster, info["X_val"]).dropna()
                thr = (float(np.quantile(np.abs(m_val.values), q_sig))
                       if len(m_val) else float("inf"))
            s = signal_from_m(m, thr)
            out[sid].append(pd.DataFrame({
                "m": m, "s": s, "thr": thr, "theta": info["theta"],
                "quarter": w.quarter}))

    return {sid: (pd.concat(parts).sort_index() if parts else
                  pd.DataFrame(columns=["m", "s", "thr", "theta", "quarter"]))
            for sid, parts in out.items()}
