from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SHIFT, RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional processing
    # Unstacking creates a 2D matrix (begin x secid) for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate Parkinson range volatility for regime-aware scaling
    # High/Low ratio normalized by log is a stable measure of intraday price range
    parkinson = np.log(h / (l + 1e-9))

    # 1. Microstructure: Normalized VWAP divergence
    # Captures institutional accumulation/distribution patterns
    micro = ZSCORE((vwap - c) / (c + 1e-6))

    # 2. Dual-Window Trend: 15-day and 60-day momentum
    # Differentiating the trend duration helps filter out short-term noise
    # ZSCORE ensures each component contributes equally to the composite
    def get_trend(window):
        up = (c > prev_c).astype(float) * vol
        dn = (c < prev_c).astype(float) * vol
        return ZSCORE(TS_MEAN(up, window) - TS_MEAN(dn, window))
    
    trend_short = get_trend(15)
    trend_long = get_trend(60)

    # 3. Overnight: Gap-to-volatility ratio
    # Normalizing the overnight gap by the Parkinson range filters out noise
    gap = (o / prev_c) - 1.0
    gap_signal = ZSCORE(gap / (parkinson + 1e-6))

    # 4. Composite: Blend components with stabilized weights
    # Weighting the long-term trend (0.4) higher than short-term components improves stability
    raw_signal = (trend_long * 0.4 + trend_short * 0.2 + micro * 0.2 + gap_signal * 0.2)

    # 5. Final output: Apply 20-bar DECAYLINEAR to stabilize rankings against noise
    # The 20-bar window provides a better trade-off between turnover and signal decay
    final_factor = RANK(DECAYLINEAR(raw_signal, 20))

    return final_factor