from __future__ import annotations
import pandas as pd
from helper import RSQUARE_T, REGBETA, TS_STD, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map inputs to wide formats for cross-sectional operations
    c = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Capture trend linearity using 20-bar window for persistence
    trend = RSQUARE_T(c, 20)

    # 2. Residualize trend against market to focus on alpha
    # Using 252 bar lookback for stable beta estimation
    beta = REGBETA(c, mkt, 252)
    trend_res = trend - beta * mkt

    # 3. Weight by volume to favor liquid, high-conviction trends
    # This filters out low-liquidity noise signals
    signal = trend_res * RANK(vol)

    # 4. Apply volatility penalty to suppress high-risk dispersion
    # TS_STD captures the recent movement intensity
    vol_penalty = TS_STD(ret, 20)
    signal = signal / (1.0 + vol_penalty)

    # 5. Smooth the signal to reduce daily churn and turnover
    # DECAYLINEAR acts as a recency-weighted moving average
    smooth_signal = DECAYLINEAR(signal, 10)

    # 6. Final rank to ensure cross-sectional neutrality for the book
    return RANK(smooth_signal)