from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    # Unstacking for cross-sectional operations; using vwap and turnover for liquidity context
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")

    # 2. Fast Idiosyncratic Isolation
    # Shortened window to 20 bars (~2 days) to capture hourly regime shifts (insight: window_tuning)
    # SHIFT(1) is strictly required to maintain causality
    beta_fast = REGBETA(ret, mkt_ret, 20)
    res_ret = ret - SHIFT(beta_fast, 1) * mkt_ret

    # 3. Component A: Liquidity-Anchored Reversion
    # Replacing EMA with WMA_CN to reduce autocorrelation and improve responsiveness (insight: strategy_mutation)
    smooth_val = WMA_CN(val, 20)
    smooth_vol = WMA_CN(vol, 20)
    price_anchor = smooth_val / (smooth_vol + 1e-12)
    z_value = ZSCORE(LOG(price_anchor / (c + 1e-12)))

    # 4. Component B: Idiosyncratic State (RSV)
    # 15-bar window captures short-term mean-reversion exhaustion points in residual space
    rsv = (c - TS_MIN(lo, 15)) / (TS_MAX(h, 15) - TS_MIN(lo, 15) + 1e-12)
    z_stoch = ZSCORE(rsv - 0.5)

    # 5. Component C: Idiosyncratic Velocity
    # Captured by 10-bar slope of residuals to target the target 10-bar horizon
    z_vel = ZSCORE(SLOPE_T(res_ret, 10))

    # 6. Component D: Session Reversal
    # Captures reversion of the 10-bar (1-day) lookback gap
    z_gap = ZSCORE(LOG(SHIFT(c, 10) / (c + 1e-12)))

    # 7. Non-Linear Synthesis with Tail Amplification
    # p=1.5 balances the stability of Parent 1 (p=1.1) and tail-focus of Parent 2 (p=2.0)
    p = 1.5
    base_alpha = SIGNEDPOWER(z_value, p) + SIGNEDPOWER(z_stoch, p) + SIGNEDPOWER(z_vel, p) + SIGNEDPOWER(z_gap, p)

    # 8. Multiplicative Conviction Gate
    # Use CORR between abs residuals and turnover to confirm alpha-generating participation
    conviction = CORR(ABS(res_ret), turn, 20)
    conv_gate = 1.0 + GREATER(conviction, 0.0) * conviction

    # 9. Risk Normalization & Skewness Penalty
    # Using cross-sectional ZSCORE for volatility to prioritize low-risk opportunities (insight: volatility_scaling)
    # 40-bar skewness filter to penalize asymmetric downside risk
    vol_penalty = ZSCORE(TS_STD(res_ret, 40))
    skew_filter = RANK(TS_SKEW(res_ret, 60))
    
    # 10. Composite Construction
    # Combining components, gating by conviction, and dampening by risk/skew
    raw_signal = (base_alpha * conv_gate) / (1.5 + GREATER(vol_penalty, 0) * vol_penalty)
    final_signal = ZSCORE(raw_signal) - 0.15 * skew_filter

    # 11. Final Smoothing
    # DECAYLINEAR(5) provides a balance between Parent 1's speed and Parent 2's turnover efficiency
    return DECAYLINEAR(RANK(final_signal), 5)