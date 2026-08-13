from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Signal: IMAX recency (days since high) normalized
    # Extend window to capture broader trends instead of immediate noise
    trend = IMAX(h, 60) / 60.0
    
    # 2. Microstructure: Normalized range-based pressure
    # Use ZSCORE to robustify the pressure signal distribution cross-sectionally
    # (c - mid) / (h - l) as a proxy for price-position within the bar
    pressure = (c - (h + l) / 2.0) / (h - l + 1e-6)
    pressure_norm = ZSCORE(pressure)
    
    # 3. Liquidity Metric: Amihud-style liquidity proxy
    # Value divided by absolute return captures the cost of moving the price
    amihud = val / (np.abs(ret) + 1e-6)
    
    # 4. Macro-Regime Filter: Conditioning signal on USDRUB trend
    # Using EMA of rate change to provide regime context for volatility
    macro_regime = EMA(usdrub.pct_change(), 60)
    
    # 5. Hybrid Signal Construction
    # Combine trend, pressure, and liquidity; smooth to reduce churn
    # We subtract normalized pressure to capture mean-reversion tendencies
    raw_signal = RANK(trend) - RANK(pressure_norm) + RANK(amihud)
    
    # 6. Final Smoothing and Regime Conditioning
    # Increased EMA to 30 to target lower turnover and higher consistency (Martin recency)
    final_factor = EMA(raw_signal * (1.0 + macro_regime), 30)
    
    return final_factor