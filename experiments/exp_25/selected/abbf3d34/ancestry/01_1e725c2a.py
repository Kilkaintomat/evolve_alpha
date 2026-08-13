from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price and liquidity data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Define liquidity-based price pressure: deviation of close from VWAP
    # This captures microstructure friction where price reverts toward volume-weighted average
    price_pressure = (vwap - c) / c
    
    # 2. Define macro-regime filter using 20-bar trend of Brent
    # This modulates the strategy performance based on energy-sector macro signals
    brent_trend = brent - SHIFT(brent, 20)
    
    # 3. Combine signals: apply macro trend to the price pressure signal
    raw_signal = price_pressure * brent_trend
    
    # 4. Smooth signal using EMA to reduce turnover and stabilize the cross-sectional ranking
    # Turnover penalty in fitness function makes smoothness critical
    smoothed_signal = EMA(raw_signal, 20)
    
    # 5. Apply cross-sectional ZSCORE to normalize values and improve stability
    # Normalized rankings reduce the impact of outliers on book weights
    return ZSCORE(smoothed_signal)