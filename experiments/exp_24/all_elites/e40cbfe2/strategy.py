from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate intraday volatility range, handling potential zeros to ensure numerical stability
    rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
    
    # Construct volume-weighted microstructure pressure: (close relative to range) * volume
    # This captures how price settles within the daily range relative to volume intensity
    pressure = (((c - lo) - (h - c)) / rng) * v
    
    # Volatility normalization: Divide by 20-day standard deviation to penalize noisy/high-vol episodes
    # This helps improve drawdown consistency (Martin ratio)
    vol_norm = TS_STD(c, 20)
    norm_signal = pressure / (vol_norm + 1e-12)
    
    # Cross-sectional ranking to standardize the signal for long-only book eligibility
    ranked_signal = RANK(norm_signal)
    
    # Smooth the signal using DECAYLINEAR to lower daily turnover while preserving trend info
    # This balances the need for signal freshness with the high costs of frequent rank re-shuffling
    return DECAYLINEAR(ranked_signal, 20)