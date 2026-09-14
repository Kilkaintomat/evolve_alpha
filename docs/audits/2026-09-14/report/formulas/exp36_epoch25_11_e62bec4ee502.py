from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Data Extraction & Wide-Format Transformation
    # Unstacking allows for cross-sectional operations (RANK, ZSCORE) per bar
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")

    # 2. Stabilized Idiosyncratic Isolation
    # 120-bar window (~12 days) balances reactivity with statistical stability
    # SHIFT(1) is critical to prevent look-ahead bias in residual calculation
    beta = REGBETA(ret, mkt_ret, 120)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Component A: Channel Position (State)
    # 20-bar window identifies local exhaustion points in the idiosyncratic cycle
    rsv = (c - TS_MIN(lo, 20)) / (TS_MAX(h, 20) - TS_MIN(lo, 20) + 1e-12)
    z_state = ZSCORE(rsv - 0.5)

    # 4. Component B: Idiosyncratic Velocity (Trend)
    # SLOPE_T over 10 bars captures the immediate directional thrust of residuals
    z_vel = ZSCORE(SLOPE_T(res_ret, 10))

    # 5. Component C: Reversion Spread
    # Measures deviation from the 20-bar mean to capture mean-reversion opportunities
    z_rev = ZSCORE(res_ret - TS_MEAN(res_ret, 20))

    # 6. Regime Interaction: Decoupling
    # Measures agreement between state and velocity; negative values imply divergence
    # Divergence often signals low-conviction or exhaustive moves
    decoupling = TS_CORR(z_state, z_vel, 20)

    # 7. Conviction Gating: Idiosyncratic Volume Confirmation
    # CORR(res_ret, turn) ensures the traded component is supported by liquidity
    # Using a 30-bar window for persistent volume-signature identification
    conviction = CORR(ABS(res_ret), turn, 30)
    conv_gate = 1.0 + GREATER(conviction, 0.0) * conviction

    # 8. Tail-Risk Mitigation (Skewness Filter)
    # Extreme negative skew often precedes liquidity-driven crashes
    # Using RANK to ensure the penalty is scale-invariant across the cross-section
    skew_penalty = RANK(TS_SKEW(res_ret, 60))

    # 9. Non-Linear Synthesis
    # SIGNEDPOWER(1.3) amplifies the tail names to fit the B2 top/bottom 3 profile
    p = 1.3
    base_signal = (SIGNEDPOWER(z_state, p) + SIGNEDPOWER(z_vel, p) + SIGNEDPOWER(z_rev, p))
    
    # Combine: (Signal * Conviction * Decoupling Adjustment) - Skewness Penalty
    # (1.1 - decoupling) reduces weight if state and trend are moving in opposite directions
    raw_signal = (base_signal * conv_gate * (1.1 - decoupling)) - skew_penalty

    # 10. Volatility Normalization
    # TS_RANK of residual volatility provides a stable regime filter compared to ZSCORE
    vol_penalty = TS_RANK(TS_STD(res_ret, 50), 250)
    dampened_signal = ZSCORE(raw_signal) / (1.2 + vol_penalty)

    # 11. Final Smoothing & Ranking
    # DECAYLINEAR(5) reduces turnover while maintaining responsiveness to the 10-bar target
    # RANK ensures cross-sectional neutrality
    return DECAYLINEAR(RANK(dampened_signal), 5)