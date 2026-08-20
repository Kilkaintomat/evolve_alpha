from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract key pricing, volume and vwap data for analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. VWAP-divergence institutional flow component
    # Measures how far the close is from the institutional average, providing stability
    # compared to high-low range signals. We use (close/vwap - 1) to identify price pressure.
    vwap_div = (c / (vwap + 1e-9) - 1)

    # 2. Daily Range Normalization
    # Normalize the divergence by the recent high-low range to keep signals scale-invariant
    # across different price regimes, helping prevent outliers from skewing the ranking.
    price_range = (h - l).rolling(60).mean().replace(0, 1e-9)
    norm_signal = vwap_div / price_range

    # 3. Smoothing for turnover reduction
    # 60-day DECAYLINEAR significantly reduces signal volatility, which is crucial
    # for meeting the T+1 execution constraint and lowering the turnover regularizer.
    smoothed_signal = DECAYLINEAR(norm_signal, 60)

    # 4. Final cross-sectional ranking
    # Produces a consistent, stable factor for the long-only portfolio ranking.
    return RANK(smoothed_signal)