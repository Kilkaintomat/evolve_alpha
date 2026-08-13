from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive fields to extract daily time series per security
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Calculate VWAP pressure: intraday price vs volume-weighted price
    # Dividing by trailing volatility prevents high-volatility days from dominating
    vol_adj = TS_STD(close, 20) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj

    # 2. Capture overnight microstructure risk using the gap between open and prior close
    # This captures structural investor habits distinct from intraday trends
    gap = (open_p / close.shift(1)) - 1

    # 3. Combine components and prioritize active names via volume ranking
    # This ensures the signal is robust to liquidity-based noise
    vol_norm = RANK(volume)
    raw_signal = (vwap_pressure + gap) * vol_norm

    # 4. Temporal smoothing with EMA to reduce turnover and align with T+1 fill
    # A 20-day EMA provides a balance between responsiveness and stability
    smoothed = EMA(raw_signal, 20)

    # 5. ZSCORE ranking ensures stability for the beta-neutral projection
    # and optimizes the signal distribution for the beta-neutral book construction
    return ZSCORE(RANK(smoothed))