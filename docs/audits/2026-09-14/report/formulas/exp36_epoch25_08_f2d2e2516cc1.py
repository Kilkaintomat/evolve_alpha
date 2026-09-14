from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Data Extraction
    # Unstacking for cross-sectional operations like RANK and ZSCORE
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 2. Causal Idiosyncratic Isolation
    # Extended window to 250 bars (~25 days) for a more stable beta estimate
    # Lagging beta (SHIFT 1) ensures no look-ahead bias in the residual return
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Component A: Channel Position (State)
    # 20-bar window captures the stock's position in its 2-day idiosyncratic range
    win_state = 20
    rsv = (c - TS_MIN(lo, win_state)) / (TS_MAX(h, win_state) - TS_MIN(lo, win_state) + 1e-12)
    z_state = ZSCORE(rsv - 0.5)

    # 4. Component B: Idiosyncratic Velocity (Trend)
    # SLOPE_T over 10 bars (1 day) identifies local directional momentum
    z_trend = ZSCORE(SLOPE_T(res_ret, 10))

    # 5. Component C: Stabilized Reversion Spread
    # Using a 3-bar mean to stabilize the 'current' idiosyncratic return against the 20-bar mean
    # This reduces turnover compared to using a single-bar return
    z_rev = ZSCORE(TS_MEAN(res_ret, 3) - TS_MEAN(res_ret, 20))

    # 6. Conviction Gating: Price-Volume Correlation
    # Identifying moves confirmed by liquidity participation (Magnitude of return vs Turnover)
    # This targets high-conviction institutional flow over retail noise
    conviction = TS_CORR(ABS(res_ret), turn, 20)

    # 7. Non-Linear Composite Synthesis
    # Combining State, Trend, and Reversion components
    # Using SIGNEDPOWER(1.25) to amplify tail signals for better B2 capture
    p = 1.25
    sig_composite = (SIGNEDPOWER(z_state, p) + SIGNEDPOWER(z_trend, p) + SIGNEDPOWER(z_rev, p))
    
    # Weight the composite by conviction to gate low-volume signals
    # Adding 1.0 to ensure the gate is always a positive multiplier
    raw_signal = sig_composite * (1.0 + conviction)

    # 8. Volatility Normalization
    # Using TS_RANK of residual volatility to exit names in high-risk regimes
    # A 40-bar window for volatility ensures the penalty is reactive to recent spikes
    vol_penalty = TS_RANK(TS_STD(res_ret, 40), 120)
    dampened_signal = raw_signal / (1.2 + vol_penalty)

    # 9. Final Smoothing and Ranking
    # Reducing DECAYLINEAR to 4 bars to improve responsiveness to the 10-bar target
    # While the parent used 6, the stabilized z_rev allows for a faster final decay
    final_rank = RANK(dampened_signal)
    return DECAYLINEAR(final_rank, 4)