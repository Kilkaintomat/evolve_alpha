from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SLOPE_T, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to memory-efficient wide format
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Momentum: Extended window to 120 bars to ensure persistence and reduce noise
    momentum = SLOPE_T(TS_MEAN(c, 120), 120)

    # 2. Macro Gate: Condition momentum on the 120-day trend of Brent oil prices
    # This forces the signal to align with broader macro-energy trends in the MOEX market
    brent_trend = (brent - EMA(brent, 120)) / (EMA(brent, 120) + 1e-9)
    macro_gate = np.sign(brent_trend)

    # 3. Microstructure: Normalized price pressure with longer EMA smoothing for stability
    price_pressure = EMA((vwap - c) / (c + 1e-9), 60)

    # 4. Composite signal generation
    # Combine macro-conditioned momentum with microstructure friction
    # Reduced relative weight of fast microstructure component to favor lower turnover
    raw_signal = (0.7 * momentum * macro_gate) + (0.3 * price_pressure)

    # 5. Temporal Smoothing: Apply EMA to ensure the signal is long-lived
    smoothed_signal = EMA(raw_signal, 60)

    # 6. Cross-sectional normalization: Standardize rankings for stable book execution
    return ZSCORE(smoothed_signal)