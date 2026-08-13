from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, EMA, SCALE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid') + 1e-6 # Avoid division by zero
    
    # Amihud-style illiquidity ratio: abs(return) / ruble turnover
    # Provides a measure of market impact and liquidity-driven price pressure
    illiquidity = abs(ret) / val
    
    # Cross-sectional normalization: scale ensures consistent contribution across all names
    # This helps in handling outliers in turnover/return data
    scaled_illiquidity = SCALE(illiquidity)
    
    # Volatility normalization: divide by 20-bar trailing standard deviation of returns
    # This suppresses signals during high-volatility regimes where RankIC often deteriorates
    vol_scale = TS_STD(ret, 20) + 1e-9
    factor = scaled_illiquidity / vol_scale
    
    # Signal smoothing: Use EMA to persist the signal, reducing turnover churn
    # This targets the high turnover observed in simple reversal mechanisms
    smoothed_factor = EMA(factor, 20)
    
    # Return the ranked wide factor matrix to ensure cross-sectional ordering
    return RANK(smoothed_factor)