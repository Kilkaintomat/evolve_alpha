# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
"""Cross-sectional market-neutral long-short backtest.

Forms a dollar-neutral book from a continuous factor (or a combined signal) using the report
converter w_i = s_i / sum_j |s_j|, applies the ТЗ execution lag (decide on bar t, fill at the
close of t+1, first earned bar t+2) and the 3 bps cost model on realized weight changes, and
returns the per-bar net return series. The same function serves the evolution inner loop
(per-factor Calmar / Sharpe) and the champion stage (combined signal), so both read one code
path and the shared foundation.eval_protocol parameters.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.market_series import market_return
from foundation.signal_from_factor import factor_to_weights_wide
from factor_research.ic_metrics import residualize_returns

DEFAULT_COMMISSION_BPS = 3.0


@dataclass(frozen=True)
class BacktestResult:
    net_returns: pd.Series      # per-bar long-short return, net of cost, indexed by begin
    gross_returns: pd.Series
    turnover: pd.Series         # per-bar 0.5 * sum|dw|
    weights: pd.DataFrame       # executed (lagged) weights, begin x secid
    cost: pd.Series


def _to_wide(x) -> pd.DataFrame:
    """Coerce a factor / signal to a wide (begin x secid) frame."""
    if isinstance(x, pd.DataFrame):
        if isinstance(x.index, pd.MultiIndex):
            return x.iloc[:, 0].unstack("secid")
        return x
    if isinstance(x, pd.Series) and isinstance(x.index, pd.MultiIndex):
        return x.unstack("secid")
    raise TypeError("run_long_short expects a wide (begin x secid) factor or a (begin, secid) Series")


def _topk_weights(factor: pd.DataFrame, k_frac: float) -> pd.DataFrame:
    r = factor.rank(axis=1, pct=True)
    long = (r >= 1.0 - k_frac).astype(float)
    short = (r <= k_frac).astype(float)
    w = long.div(long.sum(axis=1).replace(0.0, np.nan), axis=0) \
        - short.div(short.sum(axis=1).replace(0.0, np.nan), axis=0)
    return (w / 2.0).fillna(0.0)  # each leg sums to 1 -> sum|w|=1 after halving, sum w=0


def run_long_short(
    signal_or_factor,
    panel: pd.DataFrame,
    *,
    weighting: str = "continuous",
    mode: str = "continuous_rank",
    basis: str = "resid",
    returns: pd.DataFrame | None = None,
    market_provider: str | None = None,
    commission_bps: float = DEFAULT_COMMISSION_BPS,
    k_frac: float = 0.2,
    input_is_weights: bool = False,
    mask_untradeable: bool = True,
    exec_lag: int | None = None,
) -> BacktestResult:
    """Return the long-short portfolio result for a factor or a combined signal.

    weighting: "continuous" (w_i = s_i/sum|s_j|) or "topk" (equal-weight top/bottom k_frac).
    basis: return attribution, "resid" (market-neutral alpha, default) or "raw". Pass a
    precomputed *returns* frame to avoid recomputing residualization.

    mask_untradeable drops factor values of names with no traded bar at formation time
    (halted stocks keep a rolling-window factor value long after prices stop): capital is
    then allocated only across names an order could actually reach that day. Uses only
    bar-t information, so it stays causal.
    """
    factor = _to_wide(signal_or_factor)

    # The mask drops stale scores of halted names.
    if mask_untradeable and not input_is_weights:
        try:
            listed = panel["ret"].unstack("secid").notna()
            factor = factor.where(listed.reindex(index=factor.index,
                                                 columns=factor.columns, fill_value=False))
        except KeyError:
            pass  # panel without a ret column: skip the mask

    if input_is_weights:
        weights = factor
    elif weighting == "continuous":
        weights = factor_to_weights_wide(factor, mode=mode)
    elif weighting == "topk":
        weights = _topk_weights(factor, k_frac)
    else:
        raise ValueError(f"unknown weighting {weighting!r}")

    if returns is None:
        ret_wide = panel["ret"].unstack("secid")
        if basis == "resid":
            mkt = market_return(panel, provider=market_provider)
            returns = residualize_returns(ret_wide, mkt, window_bars=EVAL_PROTOCOL.beta_window_bars)
        elif basis == "raw":
            returns = ret_wide
        else:
            raise ValueError(f"unknown basis {basis!r}")

    weights, ret = weights.align(returns, join="inner")
    weights = weights.fillna(0.0)
    # ТЗ execution: decide on bar t, fill at the close of t+1, so the first bar the book
    # earns is t+2 (exec_lag_bars = 2). exec_lag = 1 recovers trade-at-signal-close.
    lag = int(exec_lag) if exec_lag is not None else EVAL_PROTOCOL.exec_lag_bars
    exec_w = weights.shift(lag).fillna(0.0)

    gross = (exec_w * ret.fillna(0.0)).sum(axis=1)
    dw = (exec_w - exec_w.shift(1).fillna(0.0)).abs().sum(axis=1)
    from foundation.trading_calendar import trading_mask
    permitted = trading_mask(ret.index)
    if not permitted.all():
        # Historical continuous-weight diagnostic: on a closed session preserve
        # the standing holdings and their price drift, not a rebalanced target.
        targets = weights.shift(max(lag - 1, 0)).fillna(0.0).to_numpy()
        changes, pnl, exposure = [], [], []
        current = np.zeros(len(weights.columns))
        for i, returns_i in enumerate(ret.fillna(0.0).to_numpy()):
            exposure.append(current.copy())
            earned = float(current @ returns_i)
            pnl.append(earned)
            drift = current * (1 + returns_i) / (1 + earned) if abs(1 + earned) > 1e-12 else current
            target = targets[i] if permitted[i] else drift
            changes.append(float(np.abs(target - drift).sum()))
            current = target
        gross = pd.Series(pnl, index=ret.index)
        dw = pd.Series(changes, index=ret.index)
        exec_w = pd.DataFrame(exposure, index=ret.index, columns=ret.columns)
    cost = (float(commission_bps) / 1e4) * dw
    net = gross - cost
    return BacktestResult(
        net_returns=net.rename("net"),
        gross_returns=gross.rename("gross"),
        turnover=(0.5 * dw).rename("turnover"),
        weights=exec_w,
        cost=cost.rename("cost"),
    )
