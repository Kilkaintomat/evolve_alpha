from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for microstructure and flow analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Volatility-normalized Overnight Gap
    # Normalize by daily range (High-Low) to filter out noise-induced gaps
    price_range = (high - low) + 1e-9
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    vol_norm_gap = gap / (price_range + 1e-9)

    # 2. Amihud-based liquidity filter (Return volatility / Turnover)
    # Captures price impact per unit of liquidity, serving as a friction proxy
    amihud = abs(ret) / (value + 1e-9)

    # 3. Microstructure signal: VWAP-to-Close deviation
    # Measures institutional pressure over the trading day
    vwap = panel['vwap'].unstack('secid')
    pressure = (close - vwap) / (close + 1e-9)

    # 4. Integrate components using additive ranking to ensure cross-sectional stability
    # Rank components individually before combination to prevent outlier dominance
    signal = RANK(vol_norm_gap) + RANK(pressure) - RANK(amihud)

    # 5. Smoothing and Persistence
    # Using a 45-bar DECAYLINEAR to balance signal decay and turnover management
    smoothed = DECAYLINEAR(signal, 45)

    return RANK(smoothed)