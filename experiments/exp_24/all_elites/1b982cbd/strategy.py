from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate microstructure signal: price deviation from VWAP
    # This captures short-term pressure; using a 20-bar scale for normalization
    vwap_dev = (c - vwap) / (c.rolling(20).std() + 1e-9)
    
    # Calculate price-volume correlation with an expanded 30-day window
    # Longer window reduces noise and turnover relative to the 3-day window variant
    price_vol_corr = TS_CORR(RANK(h), RANK(v), 30)
    
    # Combine microstructure and volume correlation signals
    # We aggregate these into a unified signal before ranking
    raw_signal = vwap_dev - price_vol_corr
    
    # Apply EMA smoothing to reduce turnover and align with 252-day recency requirements
    # This stabilizes the rank order, reducing the turnover regularizer penalty
    smoothed_signal = EMA(raw_signal, 30)
    
    # Use mkt_ret to filter market stress regimes via abstention (NaN)
    # Abstaining during low market returns is less churn-intensive than sign flipping
    mkt_trend = EMA(mkt_ret, 60)
    factor = smoothed_signal.where(mkt_trend > -0.002, np.nan)
    
    # Return the cross-sectional rank for market-neutral, long-only books
    return RANK(factor)