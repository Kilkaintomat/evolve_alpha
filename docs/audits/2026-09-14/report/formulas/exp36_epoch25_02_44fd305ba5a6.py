from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    # Essential fields for MOEX hourly dynamics
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    brent = panel["brent"].unstack("secid") # Macro context: MOEX energy sensitivity

    # 2. Robust Idiosyncratic Isolation
    # 250-bar window (~25 days) for stable beta in the hourly grid
    # SHIFT(1) ensures the residual is strictly predictive
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Component A: Marginal-Liquidity Value Gap
    # Instead of a simple ratio, we use the regression coefficient of value on turnover
    # This identifies the 'marginal ruble cost' of volume as the fair-price anchor
    marginal_price_coef = REGBETA(val, turn, 20)
    z_value = ZSCORE(c - marginal_price_coef)

    # 4. Component B: Idiosyncratic Velocity
    # Capture the acceleration of residuals over a session (10 bars)
    z_trend = ZSCORE(SLOPE_T(res_ret, 10))

    # 5. Component C: Responsive Stochastic Range
    # Reduced window to 15 bars to better match the 10-bar target horizon
    rsv = (c - TS_MIN(lo, 15)) / (TS_MAX(h, 15) - TS_MIN(lo, 15) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 6. Macro-Sensitivity Diversifier
    # Captures name-specific exposure to oil regimes which dominates MOEX variance
    macro_sens = ZSCORE(CORR(res_ret, brent, 50))

    # 7. Non-Linear Synthesis with Tail Amplification
    # Increased p to 1.5 to emphasize high-conviction tails (insight: policy_bias_optimization)
    # Subtracting z_value for mean-reversion; adding trend and state
    p = 1.5
    alpha_core = SIGNEDPOWER(z_trend, p) + SIGNEDPOWER(z_rsv, p) - SIGNEDPOWER(z_value, p)
    
    # 8. Conviction Gating: Price-Volume Synergy
    # Using a shorter 10-bar window for better responsiveness to spikes
    pv_conviction = TS_CORR(ABS(res_ret), turn, 10)
    raw_signal = alpha_core * (1.0 + GREATER(pv_conviction, 0)) + 0.2 * macro_sens

    # 9. Adaptive Risk Management
    # Continuous volatility dampening instead of binary step function
    # Only penalizes high volatility (ZSCORE > 0) to avoid amplifying noise in low-vol names
    vol_penalty = ZSCORE(TS_STD(res_ret, 40))
    dampened_signal = raw_signal / (1.2 + GREATER(vol_penalty, 0))

    # 10. Final Responsive Smoothing
    # Reduced DECAYLINEAR to 3 bars to address high autocorrelation (insight: parameter_tuning)
    return DECAYLINEAR(RANK(dampened_signal), 3)