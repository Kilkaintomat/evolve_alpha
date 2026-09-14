from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data into wide format (begin x secid) for cross-sectional operations
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    brent = panel["brent"].unstack("secid")

    # 1. Causal Idiosyncratic Return Isolation [residualization_lag]
    # Using lagged beta (60 bars ~ 6 days) to ensure residuals are truly idiosyncratic and causal
    beta_mkt = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - SHIFT(beta_mkt, 1) * mkt_ret

    # 2. Macro-Exposure Filter [strategy_mutation]
    # MOEX is energy-heavy; isolating stocks with low sensitivity to oil prices improves alpha quality
    # We use the absolute beta to capture both positive and negative oil dependencies
    beta_brent = ABS(REGBETA(ret, brent, 50))
    macro_penalty = RANK(beta_brent)

    # 3. Dynamic Liquidity-Weighted Price Anchor
    # Identifies deviations from volume-weighted fair value over the last day (10 bars)
    win_anchor = 10
    smooth_val = EMA(val, win_anchor)
    smooth_vol = EMA(vol, win_anchor)
    price_anchor = smooth_val / (smooth_vol + 1e-9)
    price_dev = ZSCORE(vwap - price_anchor)

    # 4. Stochastic Range Position (RSV)
    # 40-bar (~4 days) captures the stock's position in its weekly cycle
    win_rsv = 40
    rsv = (c - TS_MIN(lo, win_rsv)) / (TS_MAX(h, win_rsv) - TS_MIN(lo, win_rsv) + 1e-12)
    rsv_signal = ZSCORE(rsv - 0.5)

    # 5. Idiosyncratic Velocity (Trend)
    # Captures the trend of residuals over the last session (10 bars) with a fast reversal offset
    # This balances momentum and short-term mean reversion
    idio_velocity = ZSCORE(DELTA(EMA(resid_ret, 5), 10)) - 0.1 * ZSCORE(DELTA(ret, 1))

    # 6. Composite Signal Synthesis
    # Combine state (price_dev, rsv) and trend (velocity) while penalizing high macro-sensitivity
    # Subtracting macro_penalty (RANK) shifts weights toward idiosyncratic movers
    combined_raw = (price_dev + rsv_signal + idio_velocity) - 0.5 * macro_penalty
    
    # 7. Volume-Price Conviction Gate [conviction_gating]
    # Use RANKed CORR of vwap and ruble value to confirm move conviction over 20 bars
    pv_conviction = RANK(CORR(vwap, val, 20))
    gated_signal = combined_raw * (0.5 + pv_conviction)

    # 8. Robust Risk Normalization [scaling_bottleneck]
    # Penalize high idiosyncratic volatility and negative skewness using RANK to avoid scaling bias
    # Divisor is floored at 1.5 to prevent signal explosion in low-volatility names
    vol_risk = RANK(TS_STD(resid_ret, 60))
    skew_risk = RANK(TS_SKEW(resid_ret, 60))
    norm_signal = ZSCORE(gated_signal) / (1.5 + vol_risk + 0.5 * skew_risk)

    # 9. Final Smoothing and Ranking [turnover_optimization]
    # Using DECAYLINEAR(4) to provide a balance between signal decay and turnover reduction
    # The 4-bar window (~half day) provides stability for the 10-bar horizon
    return DECAYLINEAR(RANK(norm_signal), 4)