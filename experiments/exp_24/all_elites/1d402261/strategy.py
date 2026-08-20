from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    prev_close = close.shift(1)

    # Microstructure: Measure price vs vwap displacement
    # Using Zscore to ensure the signal is cross-sectionally stable
    vwap_dev = ZSCORE(close - vwap)

    # Liquidity pressure: Abnormal volume normalized to handle scale
    # Use Zscore instead of raw division to avoid extreme spikes
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-9))

    # Overnight gap: Institutional information leakage (Gap/Close)
    # Normalized by Zscore for impact within the cross-sectional rank
    gap = ZSCORE((open_p - prev_close) / (prev_close + 1e-9))

    # Combine signals: Microstructure divergence, liquidity pressure, and overnight gaps
    # Lowering the EMA window to 20 to reduce signal staleness and improve turnover
    raw_signal = vwap_dev - abnormal_vol + gap
    factor = EMA(raw_signal, 20)

    # Final cross-sectional ranking
    return RANK(factor)