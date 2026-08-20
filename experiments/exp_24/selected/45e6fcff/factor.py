from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, EMA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate microstructure deviation: price vs vwap
    # Normalize using decay-weighted rolling std for volatility adaptability
    price_diff = close - vwap
    volatility_proxy = DECAYLINEAR(price_diff.abs(), 20)
    vwap_dev = price_diff / (volatility_proxy + 1e-9)
    
    # Calculate abnormal volume to capture liquidity pressure
    # volume / SMA(volume, 60) signals structural accumulation or distribution
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)
    
    # Combine microstructure and liquidity pressure signals
    # Subtracting abnormal volume from vwap_dev captures relative trading pressure
    raw_signal = vwap_dev - abnormal_vol
    
    # Smoothing to reduce turnover and align with 252-day recency requirements
    # 60-day EMA window balances stability and information decay
    factor = EMA(raw_signal, 60)
    
    # Final cross-sectional ranking
    return RANK(factor)