from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, SHIFT, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for volume-trend analysis
    close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Calculate log price change for stable trend estimation
    price_ret = (close / SHIFT(close, 1)).apply(lambda x: x.apply(lambda v: (v - 1.0)))
    
    # Amihud-inspired liquidity proxy: average value per unit of return normalized by volume
    # This filters out liquidity-starved noise from the trend signal
    amihud = (price_ret.abs() / (value + 1e-9)).rolling(window=80).mean()
    liquidity_filter = TS_RANK(amihud, 80)
    
    # Create a volume-weighted trend signal
    # Using 80 bars to match the 'slow and smooth' requirement
    # Volume trends often precede price moves, providing predictive value
    vol_trend = EMA(price_ret * (volume / volume.rolling(80).mean()), 80)
    
    # Combine the trend signal with the liquidity filter to reward
    # names where trends are supported by quality volume
    # Inverse liquidity rank helps focus on high-liquidity, stable trend regimes
    factor = vol_trend * (1.0 - liquidity_filter)
    
    return factor