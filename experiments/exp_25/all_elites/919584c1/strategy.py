from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and context data for feature construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Abnormal turnover proxy (liquidity weight)
    # Normalizing turnover helps identify stocks with outsized interest
    adv60 = TS_MEAN(val, 60)
    abnormal_turnover = val / (adv60 + 1e-9)

    # 2. Price-VWAP divergence (mean-reversion anomaly)
    # Divergence from VWAP captures intraday price pressure
    divergence = (c - vwap) / (c + 1e-9)

    # 3. Overnight Gap anomaly
    # Capture persistence of overnight price gaps normalized by 20-day vol to reduce noise
    gap = (o - prev_c) / (prev_c + 1e-9)
    gap_norm = gap / (TS_STD(gap, 20) + 1e-9)

    # 4. Parkinson volatility proxy
    # High intraday range signifies noise; we use this as a soft penalty to prune unstable signals
    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2))
    
    # 5. Integrate signals: Combine VWAP pressure and overnight gaps, weighted by liquidity
    # We reduce the ZSCORE impact on Parkinson to avoid over-suppressing signals
    raw_signal = (divergence + 0.5 * gap_norm) * abnormal_turnover / (1.0 + 0.5 * ZSCORE(parkinson))

    # 6. Smoothing and Ranking
    # Increased DECAYLINEAR to 60 bars to reduce turnover and focus on persistent trends
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 7. Final cross-sectional rank for long-only book
    return RANK(smoothed)