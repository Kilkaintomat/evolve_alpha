from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing, volume, and gap components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure pressure: Close vs VWAP deviation
    # Captured as a percentage to normalize across price levels
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight information: Gap signal
    # Captures significant overnight movements often ignored by intraday VWAP
    gap = (o - prev_c) / (prev_c + 1e-9)

    # Combine the two components with turnover conviction
    # We weight the pressure by turnover to isolate liquid information flow
    raw_signal = (pressure + gap) * turnover

    # 3. Smoothing to reduce noise and enhance persistence
    # TS_MEAN provides a stable, low-churn lookback for persistent microstructure trends
    smoothed = TS_MEAN(raw_signal, 10)

    # 4. Non-linear scaling to protect against extreme outliers
    # Dampens the signal in volatile regimes improving overall factor robustness
    dampened = np.sign(smoothed) * np.log1p(np.abs(smoothed))

    # 5. Final cross-sectional normalization
    # Ensures the factor respects the 50-stock cross-section constraints
    return ZSCORE(dampened)