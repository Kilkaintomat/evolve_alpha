from __future__ import annotations
import pandas as pd
from helper import SHIFT, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data series for cross-sectional operations
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate 20-day price momentum
    momentum = close - SHIFT(close, 20)
    
    # Calculate volume-validated momentum
    # Divide by 20-day rolling mean volume to normalize for liquidity
    # Using a 20-bar window for median volume to capture recent liquidity context
    volume_norm = volume / volume.rolling(20, min_periods=10).mean()
    val_momentum = momentum / (volume_norm + 1e-9)
    
    # Calculate Parkinson Range volatility as a proxy for path stability
    # high/low range is a measure of intraday volatility
    parkinson_vol = ((high / (low + 1e-9)).apply(lambda x: x**2)).rolling(20, min_periods=10).mean()
    
    # Final signal is volume-validated momentum penalized by high volatility
    # This combination favors stable, high-conviction trends
    raw_alpha = val_momentum / (parkinson_vol + 1e-9)
    
    # Return cross-sectional rank of the signal to ensure stability across the universe
    return RANK(raw_alpha)