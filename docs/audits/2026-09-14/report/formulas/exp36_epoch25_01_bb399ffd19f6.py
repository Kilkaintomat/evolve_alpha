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
    # Reduced window to 60 bars (~6 trading days) to capture more dynamic MOEX regimes [window_tuning]
    resid_ret = REGRESI(ret, mkt_ret, 60)

    # 2. Dynamic Liquidity-Weighted Price Anchor
    # win=20 (~2 days) provides a responsive benchmark for local value
    win_anchor = 20
    smooth_val = EMA(val, win_anchor)
    smooth_vol = EMA(vol, win_anchor)
    price_anchor = smooth_val / (smooth_vol + 1e-9)
    # ZSCORE deviation identifies relative over/undervaluation
    price_dev = ZSCORE(vwap - price_anchor)

    # 3. Mid-Term Stochastic Range Position (RSV)
    # 80 bars (~8 days) captures the stock's position in its weekly cycle
    win_slow = 80
    rsv = (c - TS_MIN(lo, win_slow)) / (TS_MAX(h, win_slow) - TS_MIN(lo, win_slow) + 1e-12)
    rsv_signal = ZSCORE(rsv)

    # 4. Idiosyncratic Momentum (Velocity)
    # Short-term trend of residuals over the last trading day (10 bars)
    idio_velocity = ZSCORE(DELTA(EMA(resid_ret, 10), 10))

    # 5. Tail-Risk Adjustment (Skewness)
    # Shortened window to 60 bars to match resid_ret responsiveness [window_tuning]
    skew_penalty = RANK(TS_SKEW(ret, 60))

    # 6. Composite Signal Synthesis
    # Combine state (price_dev, rsv) and trend (velocity) with tail risk subtraction
    combined_raw = price_dev + rsv_signal + idio_velocity - skew_penalty
    
    # 7. Volume-Price Conviction Gate
    # Use RANKed CORR to validate price moves with volume support
    pv_conviction = RANK(CORR(vwap, vol, 20))
    gated_signal = combined_raw * pv_conviction

    # 8. Volatility Normalization
    # Use ZSCORE on numerator to prevent the rank-based penalty from overwhelming the signal [volatility_normalization]
    vol_penalty = RANK(TS_STD(resid_ret, 60))
    norm_signal = ZSCORE(gated_signal) / (1.5 + vol_penalty)

    # 9. Final Smoothing and Ranking
    # Using DECAYLINEAR(4) to reduce lag and address [autocorrelation_bottleneck]
    return DECAYLINEAR(RANK(norm_signal), 4)