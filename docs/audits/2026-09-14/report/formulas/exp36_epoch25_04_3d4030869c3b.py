from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    # Extracting necessary fields for cross-sectional and time-series analysis
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    val = panel["value"].unstack("secid")

    # 2. Robust Idiosyncratic Isolation
    # 250-bar (~25 days) beta provides a stable regime baseline for MOEX
    # SHIFT(1) is critical to ensure no look-ahead in residual returns
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Component A: Liquidity-Anchored Value Gap
    # Uses an EMA-based fair price weighted by ruble turnover to find deviations
    # Captures mean-reversion toward institutional liquidity levels
    smooth_val = EMA(val, 20)
    smooth_turn = EMA(turn, 20)
    price_anchor = smooth_val / (smooth_turn + 1e-9)
    z_value = ZSCORE(c - price_anchor)

    # 4. Component B: Idiosyncratic Velocity
    # SLOPE_T on residuals identifies clean idiosyncratic trends over the last session
    z_trend = ZSCORE(SLOPE_T(res_ret, 10))

    # 5. Component C: Stochastic Range (RSV)
    # 20-bar window targets short-term overbought/oversold conditions in hourly bars
    rsv = (c - TS_MIN(lo, 20)) / (TS_MAX(h, 20) - TS_MIN(lo, 20) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 6. Conviction Gating: Price-Volume Synergy
    # Higher conviction when absolute returns and turnover move together
    # This identifies 'real' moves versus low-liquidity noise
    pv_conviction = TS_CORR(ABS(res_ret), turn, 20)

    # 7. Non-Linear Synthesis
    # Combining Value, Trend, and State. Power 1.1 provides mild tail amplification
    # Subtracting z_value reflects mean reversion to the liquidity anchor
    p = 1.1
    sig_composite = (SIGNEDPOWER(z_trend, p) + SIGNEDPOWER(z_rsv, p) - SIGNEDPOWER(z_value, p))
    
    # Apply the price-volume gate to the composite signal
    raw_signal = sig_composite * (1.0 + GREATER(pv_conviction, 0))

    # 8. Volatility Normalization
    # Using ZSCORE of residual volatility to exit high-risk regimes
    # Capped at 0 to only dampen high-vol names, not amplify low-vol ones
    vol_penalty = ZSCORE(TS_STD(res_ret, 40))
    dampened_signal = raw_signal / (1.5 + GREATER(vol_penalty, 0))

    # 9. Final Ranking and Responsive Smoothing
    # DECAYLINEAR(4) balances the 10-bar horizon with the turnover penalty
    return DECAYLINEAR(RANK(dampened_signal), 4)