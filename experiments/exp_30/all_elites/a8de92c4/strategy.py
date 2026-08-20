from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract relevant price and volume data series
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate Amihud liquidity (absolute return per unit of ruble volume) as a proxy for liquidity risk
    amihud = (ret.abs() / panel['value'].unstack('secid')).rolling(20).mean()
    
    # Capture VWAP deviation as a measure of intraday liquidity pressure (price-volume interplay)
    vwap_dev = (c - vwap) / c
    
    # Combine with volume trend (using a medium-term moving average of volume)
    vol_trend = (TS_MEAN(v, 9) - TS_MEAN(v, 26)) / TS_MEAN(v, 12)
    
    # Interaction: Volume-driven liquidity pressure, weighted by inverse Amihud (to prioritize liquid names)
    # This mechanism identifies stocks with significant price-vwap divergence that are liquid enough to trade
    alpha = vwap_dev * vol_trend / (amihud + 1e-9)
    
    # Apply DECAYLINEAR to smooth the ranking and reduce signal churn (turnover optimization)
    smoothed_alpha = DECAYLINEAR(alpha, 10)
    
    # Return Z-scored output to normalize cross-sectional dispersion
    return ZSCORE(smoothed_alpha)