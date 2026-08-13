from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume components for microstructure signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['adj_close'].unstack('secid').shift(1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate intraday performance and overnight gap
    # Intraday momentum captures reaction to daily news
    intraday = (c / o) - 1
    overnight = (o / prev_c) - 1
    
    # Price-VWAP pressure measures trading intensity bias
    pressure = (c / vwap) - 1
    
    # Extract USDRUB trend to condition the signal (macro regime filtering)
    rub_trend = TS_MEAN(usdrub.pct_change(10), 20)
    
    # Build the base signal by aggregating components and conditioning on macro trend
    # The interaction between price pressure and macro trend filters noise
    combined = (intraday + overnight + pressure) * (1 + rub_trend)
    
    # Use 40-bar EMA to smooth the signal and reduce turnover
    # This increases the information horizon and improves survival of costs
    smoothed = EMA(combined, 40)
    
    # Return ZSCORE to maintain cross-sectional consistency for book projection
    # This forces the signal to have zero mean and unit variance per bar
    return ZSCORE(smoothed)