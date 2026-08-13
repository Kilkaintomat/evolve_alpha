from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure pressure: Close vs VWAP deviation
    # Captured as a percentage to normalize across price levels
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight information: Gap signal
    # Captures significant overnight movements often ignored by intraday VWAP
    gap = (o - prev_c) / (prev_c + 1e-9)

    # 3. Volatility adjustment via Parkinson range (High/Low)
    # Normalized range helps identify if price deviation is noise-driven or structural
    parkinson_vol = (h / (l + 1e-9)).rolling(20).apply(lambda x: np.sqrt((np.log(x)**2).mean()))
    
    # Combine raw components and normalize by volatility to weight against risk
    raw_signal = (pressure + gap) / (parkinson_vol + 1e-9)

    # 4. Smoothing to reduce noise and enhance persistence (40-bar window)
    # Longer lookback significantly reduces turnover and churn penalty
    smoothed = TS_MEAN(raw_signal, 40)

    # 5. Final cross-sectional normalization using ZSCORE
    # ZSCORE provides robust scaling without the aggressive clipping of log-based functions
    return ZSCORE(smoothed)