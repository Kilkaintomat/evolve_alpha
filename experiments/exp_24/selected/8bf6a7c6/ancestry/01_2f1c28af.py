from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, REGBETA
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate raw signal: price-volume interaction
    # Captures intraday range-based anomalous price movement relative to volume
    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-12)
    
    # Apply heavy smoothing to reduce turnover and align with low-churn requirements
    smoothed_signal = SMA_CN(raw_signal, 30, 2)
    
    # Normalize by trailing 20-day volatility to manage drawdowns (improving martin_recency)
    vol = TS_STD(ret, 20)
    volatility_scaled = smoothed_signal / (vol + 1e-12)
    
    # Compute 250-bar rolling beta to filter out market exposure
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    return residual_alpha