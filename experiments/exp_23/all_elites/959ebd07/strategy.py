from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Price-Volume Divergence: Identify VWAP deviation
    # Institutional buying often drives price above VWAP; selling below.
    # This captures microstructure alpha independent of pure return momentum.
    vwap_dev = (c / vwap) - 1

    # 2. Abnormal Turnover: Scale divergence by relative volume
    # High-volume moves are more significant than low-volume fluctuations.
    vol_norm = v / TS_MEAN(v, 60)
    signal_raw = vwap_dev * vol_norm

    # 3. Aggressive smoothing: 45-day DECAYLINEAR
    # Shortening the decay window from 120 to 45 improves signal response time
    # to market regimes while maintaining sufficient stability to control turnover.
    smoothed = DECAYLINEAR(signal_raw, 45)

    # 4. Cross-sectional normalization
    # ZSCORE ensures neutrality across the liquid universe.
    return ZSCORE(smoothed)