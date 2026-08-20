from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # ZSCORE keeps the distribution relative, preventing absolute magnitude dominance
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Extended window to 60 for long-term structural stability
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outlier noise
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)

    # 4. Adaptive Regime Filter: Broadly smoothed market volatility normalization
    # Use 120-day window to avoid sensitivity to transient market noise
    mkt_vol = TS_STD(mkt_ret, 120) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(120).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination
    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)

    # 6. Recursive Smoothing: Extended windows to reduce churn
    # Increased horizons to 480/960 to penalize short-term noise significantly
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 480) + 0.4 * DECAYLINEAR(raw_signal, 960)) * regime_mask

    # 7. Volatility adjustment: Non-linear penalty for tail risk
    # SIGNEDPOWER(..., 2) creates a convex penalty for high volatility, stronger than linear
    std_adj_long = ret.rolling(252, min_periods=60).std() + 1e-9
    std_adj_short = ret.rolling(20, min_periods=5).std() + 1e-9
    final_signal = smoothed_signal / SIGNEDPOWER(std_adj_long * (1.0 + 0.5 * RANK(std_adj_short)), 2)

    # Return cross-sectional rank for long-only book participation
    return RANK(final_signal)