from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Price-VWAP divergence (pressure vs value)
    # Normalizing with (c+1e-9) to avoid division by zero.
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal Volume: Liquidity-flow anomaly
    # TS_MEAN(v, 60) gives a baseline for structural liquidity.
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)

    # 3. Overnight Gap: Mean-reversion signal
    # Captures the overnight information decay not present in intraday VWAP.
    gap_signal = o / (c.shift(1) + 1e-9) - 1

    # 4. Additive Alpha Synthesis: Combining rank-normalized signals 
    # Using additive ranking ensures no single signal dominates via skewness.
    alpha_sum = RANK(price_pressure) + RANK(abnormal_vol) - RANK(gap_signal)

    # 5. Smoothing: Persistence enforcement
    # EMA(20) forces the ranking to be more stable, reducing signal turnover.
    # Decaylinear(180) emphasizes longer-term structural conviction over noise.
    smoothed_alpha = DECAYLINEAR(EMA(alpha_sum, 20), 180)

    # 6. Final Ranking: Cross-sectional projection for book selection
    return RANK(smoothed_alpha)