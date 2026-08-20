from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Define volume-price pressure: deviation of VWAP from close
    # This captures microstructure friction and mean-reversion tendencies
    price_pressure = (vwap - c) / c
    
    # 2. Define macro-regime modulator: 40-bar trend of Brent
    # Energy-sector macro signals provide context for market-wide price regimes
    brent_trend = brent - SHIFT(brent, 40)
    
    # 3. Combine signal with macro-trend modulation
    # The trend filter scales the price-pressure signal to align with broader market regimes
    raw_signal = price_pressure * brent_trend
    
    # 4. Smooth signal using EMA to reduce turnover and increase signal persistence
    # A 60-bar window provides a slower, more stable ranking cross-section
    smoothed_signal = EMA(raw_signal, 60)
    
    # 5. Return RANK to standardize the signal cross-sectionally
    # RANK is robust to outliers and prevents excessive position churn
    return RANK(smoothed_signal)