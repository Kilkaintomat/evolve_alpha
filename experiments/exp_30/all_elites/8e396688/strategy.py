from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, LOG, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create wide panels for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    
    # Parkinson range volatility proxy captures intraday microstructure stress
    # We use this as a proxy for liquidity friction and noise
    parkinson = (LOG(high / low)) ** 2
    
    # Overnight gap signal: captures sentiment persistence between sessions
    # Normalizing by volatility prevents dominance of high-volatility, noisy names
    gap = (open_p - prev_close) / prev_close
    vol_norm = EMA(parkinson, 20) + 1e-9
    
    # Factor construction: Combine microstructure-adjusted gap with volatility-scaled decay
    # The EMA(20) smoothing ensures persistence and reduces signal turnover
    signal = EMA(gap / vol_norm, 20)
    
    # Return a continuous rank across the cross-section to allow the book
    # to capture relative performance differences rather than absolute thresholds
    return RANK(signal)