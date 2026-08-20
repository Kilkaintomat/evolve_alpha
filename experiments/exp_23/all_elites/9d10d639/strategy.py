from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure signal: Price-VWAP divergence
    # Measures liquidity pressure by comparing price to the volume-weighted average
    vwap_pressure = (close - vwap) / (vwap + 1e-12)

    # 2. Abnormal volume signal: Volume relative to 60-day median
    # Identifies liquidity spikes; ZSCORE ensures relative ranking across the cross-section
    median_vol = volume.rolling(60).median()
    abnormal_vol = ZSCORE(volume / (median_vol + 1e-9))

    # 3. Combined mechanism: Divergence prioritized by liquidity conviction
    # Using ZSCORE for each component preserves distributional consistency
    raw_signal = ZSCORE(vwap_pressure) * abnormal_vol

    # 4. Smoothing with a 30-bar DECAYLINEAR to control turnover
    # Window chosen to balance responsiveness (information horizon) and signal noise
    smoothed_signal = DECAYLINEAR(raw_signal, 30)

    # 5. Final cross-sectional normalization
    # Ensures output is stationary and standard-normal distributed daily
    return ZSCORE(smoothed_signal)