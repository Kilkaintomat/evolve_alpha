from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    # Using unstack to align all cross-sectional variables on the (begin x secid) grid
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")

    # 2. Robust Idiosyncratic Isolation
    # 120 bars (~12 trading days) provides a stable beta estimate for MOEX
    # SHIFT(1) is critical to ensure the residual at time t uses only information available at t-1
    beta = REGBETA(ret, mkt_ret, 120)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Component A: Mean Reversion State (Stochastic)
    # 20-bar window captures short-term overextensions in the price channel
    win_fast = 20
    rsv = (c - TS_MIN(lo, win_fast)) / (TS_MAX(h, win_fast) - TS_MIN(lo, win_fast) + 1e-12)
    z_state = ZSCORE(rsv - 0.5)

    # 4. Component B: Idiosyncratic Velocity (Trend)
    # SLOPE_T on residuals filters high-frequency noise better than simple DELTA
    z_trend = ZSCORE(SLOPE_T(res_ret, 10))

    # 5. Component C: Liquidity-Weighted Value Anchor
    # Measures deviation from the 20-bar VWAP to capture relative mispricing
    z_val = ZSCORE(LOG(vwap / (TS_MEAN(c, 20) + 1e-12)))

    # 6. Price-Volume Conviction Gate
    # Captures bars where price volatility is confirmed by high turnover
    # This identifies 'smart money' flows rather than random retail churn
    conviction = TS_CORR(ABS(ret), turn, 20)

    # 7. Non-Linear Composite Synthesis
    # SIGNEDPOWER(1.25) amplifies tail signals for better B2 tail-capture
    # We combine reversion (z_val), channel state (z_state), and trend (z_trend)
    p = 1.25
    sig_composite = (SIGNEDPOWER(z_state, p) + SIGNEDPOWER(z_trend, p) - SIGNEDPOWER(z_val, p))
    
    # Apply the conviction multiplier; (1.0 + conviction) ensures we don't zero out signals
    raw_signal = sig_composite * (1.0 + conviction)

    # 8. Adaptive Volatility Normalization
    # Using a 40-bar idiosyncratic volatility ZSCORE allows for faster exits from high-risk regimes
    # Compared to the slow 120-bar TS_RANK in Parent 1
    vol_penalty = ZSCORE(TS_STD(res_ret, 40))
    dampened_signal = raw_signal / (1.5 + GREATER(vol_penalty, 0))

    # 9. Final Smoothing and Ranking
    # Reduced decay from 6 to 4 to address the 'autocorrelation_bottleneck' insight
    # This increases responsiveness to the 10-bar target horizon
    return DECAYLINEAR(RANK(dampened_signal), 4)