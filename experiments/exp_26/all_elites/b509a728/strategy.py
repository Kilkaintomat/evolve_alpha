from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, LOG, TS_MEAN, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Volatility Dampener: Parkinson range to adjust for regime-specific noise
    # Parkinson vol provides a robust measure of intraday volatility
    parkinson = ((np.log(h) - np.log(l))**2) / (4 * np.log(2))
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(20).mean())

    # 2. Overnight Gap with Log Volume Conviction
    # Scales the gap by relative volume to filter noise
    vol_mean = TS_MEAN(v, 60)
    gap = LOG(o / c.shift(1).replace(0, np.nan))
    gap_conviction = gap * (np.log(v / (vol_mean + 1e-6) + 1))
    # Apply DECAYLINEAR (120) for better persistence and lower turnover
    gap_signal = RANK(DECAYLINEAR(gap_conviction * vol_dampener, 120))

    # 3. Intraday Price Pressure (Mean Reversion)
    # Captures short-term drift relative to VWAP with range-based scaling
    pressure = RANK(((c / (vwap + 1e-9)) - 1.0) * vol_dampener)

    # 4. Microstructure friction estimator (Corwin-Schultz proxy)
    # Uses high-low range to estimate spread; clipped for stability
    ratio = (LOG(h / l))**2
    beta = ratio.rolling(2).max().rolling(60).mean()
    spread_signal = RANK(beta.clip(0, 1))

    # 5. Composite Alpha Generation
    # Weighted components targeting microstructure inefficiencies
    raw_signal = (0.5 * gap_signal) - (0.3 * pressure) + (0.2 * spread_signal)

    # 6. Final normalization
    # ZSCORE ensures stable cross-sectional distribution for the B2 projection
    return ZSCORE(raw_signal)