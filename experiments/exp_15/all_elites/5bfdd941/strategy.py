from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, CORR, LOG, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for analysis
    close = panel['adj_close'].unstack('secid')
    volume = panel['value'].unstack('secid')  # Using value as proxy for liquidity
    
    # Calculate Log Price for trend quality analysis
    log_close = LOG(close)
    
    # Define a 63-bar rolling window to capture 'slow and smooth' trend regimes
    window = 63
    
    # Generate a time index for R^2 calculation (linear growth)
    time_idx = pd.DataFrame([range(len(log_close))] * log_close.shape[1], index=log_close.columns, columns=log_close.index).T
    
    # Compute trend strength as squared correlation of log-price vs time (R^2 proxy)
    # This measures how linearly the price has trended over the last 63 bars
    trend_strength = CORR(log_close, time_idx, window)**2
    
    # Determine trend direction using the sign of the price change over the window
    trend_direction = (log_close - SHIFT(log_close, window)).apply(lambda x: x / (x.abs() + 1e-9))
    
    # Introduce a volume-liquidity adjustment to penalize illiquid spikes
    # Using volume volatility to dampen signals that are purely liquidity-driven
    vol_norm = EMA(volume, window) / (volume + 1e-9)
    
    # Factor is the product of trend quality, direction, and a liquidity normalization term
    # This favors high-conviction, linearly trending assets with stable trading volume
    factor = trend_strength * trend_direction * vol_norm
    
    return factor