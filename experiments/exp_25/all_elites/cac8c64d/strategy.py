from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_CORR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract daily bars and convert to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate Parkinson Range Volatility (High/Low) to proxy for intraday price noise
    # We use 20-bar lookback for signal stability to reduce turnover
    range_vol = (np.log(h) - np.log(l))**2
    parkinson_vol = range_vol.rolling(20, min_periods=10).mean()
    
    # Measure price-volume correlation over 20-day lookback
    # This captures whether price moves are supported by trading activity
    pv_corr = TS_CORR(c, v, 20)
    
    # Combine the price-volume signal with an inverse volatility filter
    # The factor prioritizes stocks where price-volume correlation is high
    # while tempering influence of names with extreme price range volatility
    raw_factor = pv_corr / (parkinson_vol + 1e-6)
    
    # Return the cross-sectional ranking to ensure beta-neutral book compatibility
    return RANK(raw_factor)