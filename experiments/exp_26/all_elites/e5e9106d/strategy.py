from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, ZSCORE, RANK, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack wide data: ensure adjusted prices for signal stability
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Microstructure: Improved VWAP-divergence
    # Measures mean reversion pressure relative to volume-weighted fair value
    pressure = -(c - vwap) / (c + 1e-9)
    
    # 2. Sentiment: Overnight Gap
    # Captures news-driven overnight drift
    gap = (o / (c_lag + 1e-9)) - 1
    
    # 3. Trend: Volume-weighted return trend (60-day)
    # Captures institutional trend following conviction
    vw_trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)

    # 4. Short-term Reversal: 5-day return Delta
    # Adds a faster signal component to capture short-term mean reversion
    reversal = -DELTA(ret, 5)
    
    # 5. Volatility Scaling: Dynamic range proxy
    # Using rolling mean to dynamically scale exposure to regimes
    vola = (high / (low + 1e-9)).rolling(20).mean()
    
    # 6. Composite Alpha Synthesis
    # Combine the four alpha drivers; interactions help diversify the signal source
    raw = (pressure + gap + vw_trend + reversal) / (vola + 1e-9)

    # 7. Stabilization: Winsorization
    # Clips extreme noise to improve cross-sectional stability
    raw_clipped = raw.clip(lower=raw.quantile(0.05, axis=1), upper=raw.quantile(0.95, axis=1), axis=0)

    # 8. Normalization and Smoothing
    # ZSCORE prepares for B2 projection; 20-bar EMA increases reactivity compared to 60-bar
    factor = ZSCORE(raw_clipped)
    return EMA(factor, span=20)