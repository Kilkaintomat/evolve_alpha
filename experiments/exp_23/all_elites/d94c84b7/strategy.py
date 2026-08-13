from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SHIFT, RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP divergence (lower sensitivity)
    micro = ZSCORE((vwap - c) / (c + 1e-6))

    # 2. Trend: Blend of 15-day and 60-day intensity to capture regimes
    # Using longer 60-day component to improve RankIC persistence
    up = (c > prev_c).astype(float) * vol
    dn = (c < prev_c).astype(float) * vol
    trend15 = TS_MEAN(up, 15) - TS_MEAN(dn, 15)
    trend60 = TS_MEAN(up, 60) - TS_MEAN(dn, 60)
    trend = ZSCORE(0.3 * trend15 + 0.7 * trend60)

    # 3. Overnight: Gap-to-volatility ratio
    # Normalize by log-range (Parkinson proxy) to handle volatility-dependent noise
    gap = (o / prev_c) - 1.0
    range_vol = np.log(h / (l + 1e-9)) + 1e-6
    gap_signal = ZSCORE(gap / range_vol)

    # 4. Composite: Blend components with lower weights for microstructure
    # Reduced volatility from high-frequency components by balancing with long-term trend
    raw_signal = (trend * 0.5 + micro * 0.2 + gap_signal * 0.3)

    # 5. Final output: Apply DECAYLINEAR (20-day) to reduce turnover regularizer penalty
    # The window extension from 5 to 20 bars significantly lowers annual turnover
    final_factor = RANK(DECAYLINEAR(raw_signal, 20))

    return final_factor