from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = panel['close'].unstack('secid').shift(1) # Previous close for gap calc
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-VWAP divergence (60-day window for stability)
    # Captures mean-reversion pressure relative to benchmark
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight Gap (Independent alpha source)
    # Captures market reaction to overnight information flow
    gap = np.log(o / (cp + 1e-9))

    # 3. Abnormal Volume (Institutional interest proxy)
    # Normalizes current volume against 60-day trend to detect spikes
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)

    # 4. Additive fusion via Z-scoring
    # Standardizes each feature so they contribute equally without multiplicative skew
    raw_alpha = ZSCORE(price_pressure) + ZSCORE(gap) + ZSCORE(abnormal_vol)

    # 5. Volume-Price conviction for regime confirmation
    # Filters signals based on trend-flow alignment
    v_p_conviction = CORR(RANK(ret), RANK(v), 30)
    combined_alpha = raw_alpha * v_p_conviction

    # 6. Long-horizon smoothing (250-bar decay)
    # Reduces turnover to lower costs and align with long-term structural regimes
    smoothed_alpha = DECAYLINEAR(combined_alpha, 250)

    # Return cross-sectional rank for stable long-only book
    return RANK(smoothed_alpha)