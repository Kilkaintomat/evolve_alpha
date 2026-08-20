from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price/volume primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_lag = c.shift(1)

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Adjusted to 10-day mean to better capture transient shocks (shorter lookback)
    ratio = (np.log(h / l))**2
    beta = ratio.rolling(2).max().rolling(10).mean()
    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Overnight Gap: Captures information/liquidity friction from non-trading hours
    gap = (o / c_lag) - 1.0

    # 3. Path Quality Filter: Penalizes stocks below 20-day highs to avoid liquidity traps
    # Using 20-day high as a benchmark for trend health
    path_quality = c / TS_MAX(h, 20)

    # 4. Relationship Strength: Short-window (5-day) correlation for transient anomalies
    # Reduced window to match 1.5-bar decay horizon
    mid = (h + l) / 2
    adv20 = TS_MEAN(val, 20)
    conviction = TS_CORR(mid, adv20, 5)

    # 5. Alpha Synthesis: Combine friction with overnight gaps and conviction, filtered by path quality
    # Path quality dampens the signal for stocks in secular downtrends
    raw_signal = ((conviction * spread) + gap) * path_quality

    # 6. Smoothing: Faster 5d EMA reduces lag to minimize turnover regularizer impact
    # Aligned with the rapid information decay characteristic
    smoothed = EMA(raw_signal, 5)

    # Return cross-sectional rank for stable beta-neutral positioning
    return RANK(smoothed)