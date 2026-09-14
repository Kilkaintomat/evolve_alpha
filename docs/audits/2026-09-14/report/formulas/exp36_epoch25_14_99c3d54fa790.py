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

    # 1. Faster Idiosyncratic Return Isolation
    # Reducing window from 500 to 120 to capture more dynamic idiosyncratic moves while maintaining stability
    resid_ret = REGRESI(ret, mkt_ret, 120)

    # 2. Responsive Liquidity-Weighted Price Anchor
    # Shortening EMA from 40 to 20 bars to reduce signal lag [parameter_mapping]
    win_anchor = 20
    smooth_val = EMA(val, win_anchor)
    smooth_vol = EMA(vol, win_anchor)
    price_anchor = smooth_val / (smooth_vol + 1e-9)
    # ZSCORE ensures relative over/undervaluation is comparable across the universe
    price_dev = ZSCORE(vwap - price_anchor)

    # 3. Monthly Stochastic Range (RSV)
    # 120 bars (~12 days) captures position in the local cycle
    win_slow = 120
    rsv = (c - TS_MIN(lo, win_slow)) / (TS_MAX(h, win_slow) - TS_MIN(lo, win_slow) + 1e-12)
    rsv_signal = ZSCORE(rsv)

    # 4. Idiosyncratic Velocity
    # Measures trend of residuals over the last trading day (10 bars)
    idio_velocity = ZSCORE(DELTA(EMA(resid_ret, 10), 10))

    # 5. Tail-Risk Filter (Skewness)
    # Captures crash risk; names with positive return skew tend to underperform long-term
    # [new_mechanism_search]
    skew_risk = ZSCORE(TS_SKEW(ret, 120))

    # 6. Volume-Price Conviction Gate
    # Use RANK(CORR) to robustly identify volume-supported price moves
    pv_conviction = RANK(CORR(vwap, vol, 40))

    # 7. Composite Signal Synthesis
    # Combine state (price_dev, rsv), trend (velocity), and risk (skew) [feature_synthesis]
    # Subtracting skew_risk to penalize potential 'lottery' stocks
    combined_raw = price_dev + rsv_signal + idio_velocity - 0.5 * skew_risk
    
    # Gate signal by conviction; SCALE ensures values are bounded for normalization
    gated_signal = SCALE(combined_raw) * (1.0 + pv_conviction)

    # 8. Volatility Normalization
    # Using ZSCORE(signal) / TS_STD(resid) to normalize by idiosyncratic noise [normalization_bias]
    vol_dampener = TS_STD(resid_ret, 60)
    norm_signal = ZSCORE(gated_signal) / (1.0 + RANK(vol_dampener))

    # 9. Final Smoothing and Ranking
    # Reduced EMA from 5 to 3 to improve turnover/IC decay alignment [parameter_mapping]
    return EMA(RANK(norm_signal), 3)