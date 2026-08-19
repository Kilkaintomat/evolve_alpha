from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant series to wide format for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Corwin-Schultz proxy: log(high/low)^2 captures spread/volatility
    # This is a standard proxy for microstructure noise and liquidity costs
    spread_proxy = (LOG(high / low)) ** 2
    
    # Amihud Illiquidity: |ret| / ruble_volume, smoothed over 60 bars
    # Captures structural liquidity frictions that define the regime for reversal
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
    
    # Interaction: Liquidity friction * Volatility proxy
    # Stocks with high spread and high liquidity friction often exhibit mean-reversion
    # due to temporary liquidity shock, creating a structural alpha opportunity
    raw_alpha = - (spread_proxy * amihud)
    
    # Apply DECAYLINEAR(60) to increase signal persistence and lower churn
    # This matches the information decay better than a short-term EMA
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # Cross-sectional normalization for a stable ranking
    return ZSCORE(smoothed_alpha)