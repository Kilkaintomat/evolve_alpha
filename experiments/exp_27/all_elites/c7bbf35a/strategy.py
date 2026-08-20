from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure analysis
    # Use turnover (shares traded / shares outstanding) as the liquidity base
    # Use (high - low) normalized by close as the volatility proxy
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # Calculate Parkinson-range-like volatility proxy (daily range) to normalize liquidity
    # Add a small epsilon to denominator to prevent division by zero
    volatility_proxy = (high - low) / (close + 1e-12)
    
    # Create a liquidity-volatility interplay signal
    # Stocks with high turnover relative to their price range often exhibit microstructure anomalies
    signal = turnover / (volatility_proxy + 1e-6)
    
    # Apply ZSCORE to normalize cross-sectionally for stability
    z_signal = ZSCORE(signal)
    
    # Apply EMA smoothing (6-day half-life) to reduce turnover and enforce signal persistence
    # This addresses the high turnover regularizer observed in previous iterations
    smoothed_signal = EMA(z_signal, 6)
    
    return smoothed_signal