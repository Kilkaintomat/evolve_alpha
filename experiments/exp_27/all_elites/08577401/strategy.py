from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, WMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data streams for signal computation
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    close_prev = close.shift(1)
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized Shadow Ratios (relative wick lengths)
    # Captures intraday buying/selling pressure via volatility-adjusted wick lengths
    range_ = (high - low + 1e-9)
    upper_wick = (high - np.maximum(open_p, close)) / range_
    lower_wick = (np.minimum(open_p, close) - low) / range_
    
    # 2. Flow: Volume-weighted price pressure
    # Logarithmic scaling dampens sensitivity to transient high-volume spikes
    avg_vol = volume.rolling(20).mean()
    rel_vol = np.log1p(volume / (avg_vol + 1e-9))
    price_pressure = (np.sign(close - open_p) * rel_vol)
    
    # 3. Macro-Conditioned Gap: Overnight discovery
    # Conditioned on the market trend to ensure systemic alignment
    mkt_ovn = mkt_ret.rolling(2).sum() # Proxies overnight market trend
    gap = (open_p / close_prev - 1) * np.sign(mkt_ovn)
    
    # 4. Alpha Construction: Combine microstructure shadows, pressure, and macro-gap
    # Weighted price_pressure higher to amplify the institutional flow signal component
    raw_signal = (upper_wick - lower_wick) + (price_pressure * 0.25) + gap
    
    # 5. Temporal Smoothing: WMA_CN provides adaptive responsiveness compared to linear decay
    # Controls churn and manages turnover while maintaining signal decay relevance
    smoothed = WMA_CN(raw_signal, 60)
    
    # 6. Final normalization for cross-sectional ranking consistency
    # ZSCORE ensures stable input for the subsequent beta-neutral book projection
    return ZSCORE(RANK(smoothed))