from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack price/volume data
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Corwin-Schultz spread proxy: log of (high/low)^2 ratio captures microstructure volatility
    # High volatility often precedes short-term reversals in liquid securities
    spread_proxy = (LOG(high / low)) ** 2
    
    # Liquidity weighting: normalize spread by trailing 60-bar median turnover
    # This interaction ensures we favor microstructure signals in deep, liquid markets
    # and reduces the noise contribution of illiquid, high-spread names
    liquidity_weight = DECAYLINEAR(turnover, 60)
    signal = -spread_proxy * liquidity_weight
    
    # Apply 60-bar DECAYLINEAR to enforce persistence and reduce churn
    # This replaces the brittle 20-bar EMA to lower turnover costs
    smoothed_factor = DECAYLINEAR(signal, 60)
    
    # Return the ranked factor for cross-sectional comparison
    # RANK ensures we focus on the relative ordering across the universe
    return RANK(smoothed_factor)