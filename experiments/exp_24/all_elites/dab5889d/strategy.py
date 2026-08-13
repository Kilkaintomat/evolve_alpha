from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # Calculate intraday volatility using the range (High-Low) as a stability filter
    # Dividing by (c + 1e-9) ensures scaling relative to price level
    range_vol = (h - lo) / (c + 1e-9)

    # Calculate execution pressure: divergence between close and VWAP
    # Higher divergence indicates accumulated buying/selling pressure vs average market execution
    pressure = (c - vw) / (c + 1e-9)

    # Normalize pressure by the range volatility to penalize noise-heavy price action
    # Adding small constant in denominator to avoid division by zero
    signal = pressure / (range_vol.rolling(20, min_periods=5).mean() + 1e-6)

    # Apply DECAYLINEAR smoothing to ensure signal persistence and reduce daily turnover
    # 60-bar window aligns with institutional rebalancing regimes
    smoothed_signal = DECAYLINEAR(signal, 60)

    # Return the cross-sectional ranking
    # Ranking ensures the outcome is a stationary relative-performance signal
    return RANK(smoothed_signal)