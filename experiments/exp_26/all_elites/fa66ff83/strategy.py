from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Long-term Trend Momentum: 252-day decay for stable persistence
    # Volume-weighting captures high-conviction institutional flow
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_norm, 252)

    # 2. Lead-Lag Alpha: Capture market sensitivity using correlation between stock ret and lagged market ret
    # Correlation captures the lead-lag effect relative to the IMOEX benchmark
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Volume-Weighted Overnight Gap: Capture sentiment shift
    # Incorporate relative volume to ensure the gap reflects genuine liquidity flow
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = overnight_gap * vol_norm

    # 4. Cross-sectional Volatility Dampener
    # Using ZSCORE of 60-day rolling volatility to stabilize the signal
    vol_raw = (panel['high'].unstack('secid') / panel['low'].unstack('secid') - 1.0).rolling(60).mean()
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_raw).clip(0, None))

    # 5. Signal Synthesis: Balanced combination to capture multiple anomaly sources
    # Trend momentum (0.5), Lead-Lag (0.25), and Gap signal (0.25)
    raw_signal = (0.5 * ZSCORE(trend) + 0.25 * ZSCORE(lead_lag) + 0.25 * ZSCORE(gap_signal)) * vol_dampener

    # 6. Final Ranking for Beta-Neutral book execution
    # Cross-sectional RANK ensures stable weights and uniform distribution
    return RANK(raw_signal)