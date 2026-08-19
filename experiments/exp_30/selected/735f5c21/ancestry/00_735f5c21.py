from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate Overnight Gap: (open - prev_close) / prev_close
    gap = (open_p - close_lag) / (close_lag + 1e-9)
    
    # Calculate Amihud Illiquidity proxy: |ret| / volume, smoothed to indicate friction
    # Use a 60-bar window for stability as per insight on signal turnover
    amihud = TS_MEAN(ret.abs() / (vol + 1e-6), 60)
    
    # Calculate Intraday Volatility proxy: abs(close - open) / open
    # Used to normalize the overnight gap signal
    day_vol = (close - open_p).abs() / (open_p + 1e-9)
    
    # Interaction: Combine gap with volatility normalization and liquidity filter
    # We want to favor gaps that are not just noise (high vol) and are liquid (low amihud)
    # The signal is smoothed with an EMA(60) to ensure low turnover and persistence
    raw_signal = gap / (day_vol + 1e-3) / (amihud + 1e-6)
    
    # Apply heavy EMA smoothing (window ~60) to reduce signal churn significantly
    # This directly addresses the turnover issues noted in generation insights
    factor = EMA(raw_signal, 60)
    
    return factor