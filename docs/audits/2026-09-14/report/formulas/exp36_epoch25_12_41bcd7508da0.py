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

    # 1. Idiosyncratic Return Isolation
    # Shortened window to 60 bars (~6 days) to improve responsiveness to MOEX regime shifts
    resid_ret = REGRESI(ret, mkt_ret, 60)

    # 2. Dynamic Liquidity-Weighted Price Anchor
    # vwap deviation from a 20-bar volume-weighted anchor identifies fair-value gaps
    smooth_val = EMA(val, 20)
    smooth_vol = EMA(vol, 20)
    price_anchor = smooth_val / (smooth_vol + 1e-9)
    price_dev = ZSCORE(vwap - price_anchor)

    # 3. Stochastic Range Position (RSV)
    # 60 bars (~6 days) captures the stock's position in its weekly cycle
    win_cycle = 60
    rsv = (c - TS_MIN(lo, win_cycle)) / (TS_MAX(h, win_cycle) - TS_MIN(lo, win_cycle) + 1e-12)
    rsv_signal = ZSCORE(rsv)

    # 4. Idiosyncratic Momentum (Velocity)
    # Captures the trend of residuals over the last trading day (10 bars)
    # Subtracting a fast DELTA introduces a short-term reversal component to improve rank_icir
    idio_velocity = ZSCORE(DELTA(EMA(resid_ret, 10), 10)) - 0.2 * ZSCORE(DELTA(ret, 1))

    # 5. Tail-Risk Filter (Skewness)
    # Penalize negative skewness (crash risk) within a 60-bar window [window_tuning]
    skew_penalty = RANK(TS_SKEW(ret, 60))

    # 6. Composite Signal Synthesis
    # Combining relative value, cycle position, and momentum while subtracting tail risk
    combined_raw = price_dev + rsv_signal + idio_velocity - skew_penalty
    
    # 7. Volume-Price Conviction Gate
    # Identify moves validated by volume-price correlation
    pv_conviction = RANK(CORR(vwap, vol, 20))
    gated_signal = combined_raw * pv_conviction

    # 8. Volatility Normalization [volatility_normalization]
    # Penalize names with above-average idiosyncratic volatility using ZSCORE rather than RANK
    # Offset by 2.0 to prevent division by near-zero and stabilize signal tails
    vol_std = TS_STD(resid_ret, 60)
    vol_penalty = ZSCORE(vol_std)
    norm_signal = gated_signal / (2.0 + GREATER(vol_penalty, 0))

    # 9. Final Ranking and Minimal Smoothing [autocorrelation_bottleneck]
    # Reducing EMA to 1 bar (effectively no lag) to capture fast signal decay
    # RANK ensures we return a cross-sectional factor
    return EMA(RANK(norm_signal), 1)