from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Raw data extraction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Price-Channel Position: (c - min) / (max - min) over 20 days
    # Using 20-day window to capture slightly slower momentum trends than the parent.
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng

    # 2. Abnormal Volume: volume relative to its 60-day EMA
    # Captures flow shocks (institutional activity) vs absolute volume rank.
    vol_ema = EMA(v, 60)
    abnormal_vol = v / (vol_ema + 1e-9)

    # 3. Microstructure Momentum: Correlation of position and abnormal volume
    # Using 20-day correlation to stabilize the signal and reduce turnover.
    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(abnormal_vol), 20)

    # 4. Smoothing and Cross-sectional Enforcement
    # Applying linear decay to weight recent signals more while maintaining stability.
    # ZSCORE enforces strong cross-sectional ordering to improve RankIC.
    smoothed = DECAYLINEAR(raw_signal, 20)
    return ZSCORE(smoothed)