from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    # Use vwap to gauge intraday price deviation from institutional benchmarks
    vwap = panel['vwap'].unstack('secid')

    # 1. Continuous price pressure mechanism: (close - open) / range
    # Replaces boolean GREATER to smooth cross-sectional distribution
    price_pressure = (close - open_p) / (high - low + 1e-12)

    # 2. Volume-weighted pressure interaction
    # Incorporate relative volume to weight signals by institutional flow conviction
    vol_ma = volume.rolling(20).mean()
    volume_weight = volume / (vol_ma + 1e-9)
    weighted_pressure = price_pressure * volume_weight

    # 3. Microstructure friction
    # VWAP interaction captures mean reversion tendencies
    vwap_dev = (close / vwap - 1)

    # 4. Volatility-normalized alpha construction
    # Normalize components to prevent high-vol stocks from dominating the signal
    vol_adj = TS_STD(close, 60) + 1e-9
    raw_signal = (weighted_pressure + vwap_dev) / vol_adj

    # 5. Temporal smoothing for persistence
    # Exponential smoothing reduces noise-induced turnover without excessive lag
    smoothed = EMA(raw_signal, span=40)

    # 6. Final cross-sectional ranking
    # ZSCORE and RANK prepare a stable input for beta-neutral projection
    return ZSCORE(RANK(smoothed))