from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Microstructure: Relative VWAP deviation captures short-term mean reversion
    # Added small constant to prevent division by zero in volatile periods
    price_pressure = (c - vwap) / (c + 1e-9)
    
    # Liquidity component: Relative volume (today vs 60-day trend)
    # Detecting abnormal volume spikes helps filter out low-conviction price moves
    avg_vol = TS_MEAN(vol, 60)
    rel_vol = vol / (avg_vol + 1e-9)
    
    # Combine price-volume interplay into a continuous signal
    # Using ZSCORE to normalize the raw signal distribution cross-sectionally
    raw_alpha = ZSCORE(price_pressure) * ZSCORE(rel_vol)
    
    # Apply DECAYLINEAR smoothing to improve persistence and reduce churning
    # 21-day window aligns with typical trading month and expected decay horizon
    smoothed_alpha = DECAYLINEAR(raw_alpha, 21)
    
    # Final cross-sectional ranking for the long-only book
    return RANK(smoothed_alpha)