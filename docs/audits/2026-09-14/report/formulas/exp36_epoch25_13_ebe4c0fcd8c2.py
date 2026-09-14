from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    # Preparing essential fields for MOEX hourly cross-sectional ranking
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    brent = panel["brent"].unstack("secid")

    # 2. Robust Idiosyncratic Isolation
    # Reduced window to 120 bars (from 250) to increase signal agility (insight: parameter_tuning)
    # SHIFT(1) is vital to ensure the residual is purely predictive
    beta = REGBETA(ret, mkt_ret, 120)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Component A: Marginal-Liquidity Fair Value
    # Transforming to LOG ratio (insight: strategy_mutation) for price-scale invariance
    marginal_price_coef = REGBETA(val, turn, 20)
    z_value = ZSCORE(LOG(c / (ABS(marginal_price_coef) + 1e-12)))

    # 4. Component B: Idiosyncratic Velocity
    # Captures short-term (1-day) directional thrust in residuals
    z_trend = ZSCORE(SLOPE_T(res_ret, 10))

    # 5. Component C: Liquidity-Imbalance Volatility [new_mechanism_search]
    # Captures volatility per unit of liquidity; identifies exhaustive moves
    hl_vol = (h - lo) / (LOG(vol + 1.1))
    z_hl_vol = ZSCORE(hl_vol)

    # 6. Component D: Responsive Stochastic Range
    # Measures position within the 15-bar local channel
    rsv = (c - TS_MIN(lo, 15)) / (TS_MAX(h, 15) - TS_MIN(lo, 15) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 7. Macro-Sensitivity Diversifier
    # Sensitivity to Brent oil dominating MOEX variance
    macro_sens = ZSCORE(CORR(res_ret, brent, 50))

    # 8. Synthesis with Tail Amplification
    # Multiplicative interaction between trend and state to focus on high-conviction moves
    # Mean reversion from z_value and z_hl_vol subtracted
    p = 1.3
    alpha_core = SIGNEDPOWER(z_trend + z_rsv, p) - SIGNEDPOWER(z_value, p) - 0.5 * SIGNEDPOWER(z_hl_vol, p)
    
    # 9. Conviction Gating: Using Rank-based Correlation
    # Shorter 5-bar window to capture lead-lag effects between volume and residuals
    pv_conviction = RANK(TS_CORR(ABS(res_ret), turn, 5))
    raw_signal = alpha_core * (1.0 + pv_conviction) + 0.3 * macro_sens

    # 10. Adaptive Risk Management
    # Smooth continuous dampening using Parent 2's logic but with Parent 1's vol estimate
    # Prevents binary jumps and scales exposure by idiosyncratic risk
    vol_penalty = TS_RANK(TS_STD(res_ret, 40), 120)
    dampened_signal = raw_signal / (1.5 + vol_penalty)

    # 11. Final Ranking and Responsive Smoothing
    # Reduced DECAYLINEAR to 2 bars to stay below the 0.9 autocorrelation threshold
    return DECAYLINEAR(RANK(dampened_signal), 2)