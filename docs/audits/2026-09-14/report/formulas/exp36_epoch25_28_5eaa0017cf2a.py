from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    # Essential fields for MOEX hourly cross-sectional ranking
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    brent = panel["brent"].unstack("secid")

    # 2. Multi-Scale Idiosyncratic Isolation
    # Reduced window to 60 bars (approx 6 days) to improve regime-shift capture
    # SHIFT(1) maintains causality for the residual calculation
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Component A: Overnight Gap (Mean Reversion)
    # Captures the risk premium of overnight holdings, which is high on MOEX
    overnight_gap = ZSCORE(o / SHIFT(c, 1) - 1.0)

    # 4. Component B: Liquidity Velocity
    # Replaces the unstable REGBETA(val, turn) with a cleaner value momentum signal
    z_liq_vel = ZSCORE(SLOPE_T(val, 20))

    # 5. Component C: Idiosyncratic Trend
    # Captures the local 1-day thrust in residuals
    z_trend = ZSCORE(SLOPE_T(res_ret, 10))

    # 6. Component D: Stochastic State
    # Measures position within the recent price channel
    rsv = (c - TS_MIN(lo, 20)) / (TS_MAX(h, 20) - TS_MIN(lo, 20) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 7. Macro-Sensitivity Diversifier
    # Non-linear sensitivity to Brent oil (regime-dependent sign)
    macro_sens = SIGN(DELTA(brent, 10)) * CORR(res_ret, brent, 50)

    # 8. Conviction Gating
    # 20-bar window to ensure participation of 'smart money' in volatility moves
    # Replaces the unstable 5-bar window from Parent 1
    vol_participation = TS_CORR(TS_STD(res_ret, 10), turn, 20)
    conviction = 1.0 + RANK(vol_participation)

    # 9. Synthesis with Tail Amplification
    # Apply power before summation to preserve extreme relative signals [insight: synthesis_optimization]
    p = 1.2
    alpha_core = (
        SIGNEDPOWER(z_trend, p) + 
        SIGNEDPOWER(z_rsv, p) - 
        SIGNEDPOWER(overnight_gap, p) - 
        0.5 * SIGNEDPOWER(z_liq_vel, p)
    )

    # 10. Adaptive Risk Normalization
    # Using absolute residual returns for a more stable denominator than variance
    vol_penalty = TS_RANK(TS_MEAN(ABS(res_ret), 40), 120)
    raw_signal = (alpha_core * conviction + 0.2 * macro_sens) / (1.2 + vol_penalty)

    # 11. Final Ranking
    # Removed DECAYLINEAR to drop autocorrelation below 0.9 and increase agility
    return RANK(raw_signal)