from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack wide data: ensure we use adjusted prices for trend signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Microstructure: Price divergence from VWAP (intraday)
    # Captures mean reversion to volume-weighted fair value
    pressure = -(c - vwap) / (c + 1e-9)
    
    # 2. Sentiment: Overnight Gap
    # Captures news-driven drift separate from intraday microstructure noise
    gap = (o / (c_lag + 1e-9)) - 1
    
    # 3. Trend: Volume-weighted return trend
    # Measures institutional conviction during the day
    vw_trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)
    
    # 4. Volatility Scaling: Adaptive range proxy
    # Using a 60-day range to scale importance during stable regimes
    vola = (high / (low + 1e-9)).rolling(60).mean()
    
    # 5. Composite signal construction
    # Combine the three alpha drivers with adaptive scaling
    raw = (pressure + gap + vw_trend) / (vola + 1e-9)

    # 6. Stabilization: Winsorization/Clipping
    # Clips extremes to 3 standard deviations to reduce influence of signal-noise spikes
    raw_clipped = raw.clip(lower=raw.quantile(0.02, axis=1), upper=raw.quantile(0.98, axis=1), axis=0)

    # 7. Final cross-sectional normalization and smoothing
    # Normalization ensures the factor is ready for beta-residual projection
    factor = ZSCORE(raw_clipped)
    
    # Smoothing with 60-bar EMA to align with lower turnover targets
    return EMA(factor, span=60)