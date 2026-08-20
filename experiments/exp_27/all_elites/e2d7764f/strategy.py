from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for vectorised operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    close_prev = close.shift(1)
    volume = panel['volume'].unstack('secid')
    
    # Microstructure: Normalized Shadow Ratios (Continuous replacement for boolean logic)
    # Captures intraday buying/selling pressure via wick lengths relative to the total range
    range_ = (high - low + 1e-9)
    upper_wick = (high - np.maximum(open_p, close)) / range_
    lower_wick = (np.minimum(open_p, close) - low) / range_
    
    # Flow: Price-pressure proxy weighted by logarithmic volume to dampen churn
    # Using LOG(1 + rel_vol) to reduce the sensitivity to extreme high-turnover bars
    avg_vol = volume.rolling(20).mean()
    rel_vol = np.log1p(volume / (avg_vol + 1e-9))
    price_pressure = (np.sign(close - open_p) * rel_vol)
    
    # Overnight Gap: Capturing alpha from overnight price discovery
    # Independent mechanism to diversify beyond intraday signals
    gap = (open_p / close_prev - 1)
    
    # Alpha Construction: Combine microstructure shadows, volume-weighted pressure, and gap
    # Summing these distinct signals provides a more robust ensemble
    raw_signal = (upper_wick - lower_wick) + (price_pressure * 0.1) + gap
    
    # Temporal smoothing (60-bar DECAYLINEAR)
    # Controls signal persistence and manages turnover costs
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # Final cross-sectional ranking and normalization
    # ZSCORE ensures a standard normal distribution for the beta-neutral projection
    return ZSCORE(RANK(smoothed))