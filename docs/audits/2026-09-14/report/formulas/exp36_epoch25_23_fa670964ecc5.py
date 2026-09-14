from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    # Using unstack to prepare for cross-sectional RANK/ZSCORE transformations
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    brent = panel["brent"].unstack("secid")

    # 2. Refined Idiosyncratic Isolation
    # 180-bar window (~18 days) balances stability with regime responsiveness
    # SHIFT(1) is mandatory to ensure the residual is strictly predictive for t+1
    beta = REGBETA(ret, mkt_ret, 180)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Component A: Liquidity-Anchored Fair Value
    # Uses REGBETA to find the marginal ruble cost of volume as a price anchor
    # Log-ratio ensures stationarity across different price levels (insight: strategy_mutation)
    marginal_price_anchor = ABS(REGBETA(val, turn, 20))
    z_value = ZSCORE(LOG(c / (marginal_price_anchor + 1e-9)))

    # 4. Component B: Idiosyncratic Velocity
    # Captures the acceleration of residuals over the 10-bar horizon
    z_trend = ZSCORE(SLOPE_T(res_ret, 10))

    # 5. Component C: Channel State (RSV)
    # 15-bar window captures short-term mean-reversion points in idiosyncratic space
    rsv = (c - TS_MIN(lo, 15)) / (TS_MAX(h, 15) - TS_MIN(lo, 15) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 6. Component D: Liquidity-Normalized Volatility (Amihud Proxy)
    # Captures price impact per unit of liquidity (insight: new_mechanism_search)
    liquidity_impact = (h - lo) / LOG(vol + 2.0)
    z_impact = ZSCORE(TS_MEAN(liquidity_impact, 10))

    # 7. Component E: Macro-Energy Sensitivity
    # MOEX is highly sensitive to Brent; capturing name-specific oil exposure
    macro_sens = ZSCORE(CORR(res_ret, brent, 50))

    # 8. Synthesis with Tail Amplification
    # p=1.5 emphasizes extreme tail names for the narrow B2 book
    # Subtracting z_value for mean-reversion; trend and state for momentum/exhaustion
    p = 1.5
    alpha_core = SIGNEDPOWER(z_trend, p) + SIGNEDPOWER(z_rsv, p) - SIGNEDPOWER(z_value, p)
    
    # 9. Dynamic Gating: Synergy between residuals and liquidity impact
    # Weighting the core alpha by the liquidity impact score to focus on high-impact bars
    raw_signal = alpha_core * (1.0 + GREATER(z_impact, 0) * z_impact) + 0.25 * macro_sens

    # 10. Continuous Risk Dampening
    # Penalizes high-volatility residuals to stabilize B2 book weights
    vol_penalty = ZSCORE(TS_STD(res_ret, 40))
    dampened_signal = raw_signal / (1.2 + GREATER(vol_penalty, 0))

    # 11. Final Responsive Smoothing
    # DECAYLINEAR(2) addresses the high autocorrelation bottleneck (insight: parameter_tuning)
    # RANK ensures cross-sectional neutrality for the dollar-neutral optimizer
    return DECAYLINEAR(RANK(dampened_signal), 2)