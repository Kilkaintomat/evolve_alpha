from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price/volume primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Use shorter lookback to capture meaningful transient spikes
    ratio = (np.log(h / l))**2
    beta = ratio.rolling(2).max().rolling(10).mean() 
    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
    # Spread proxy remains a robust measure of liquidity
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Overnight Gap: Captures information friction from non-trading hours
    # High alpha contribution; amplified relative to microstructure
    gap = (o / c.shift(1)) - 1.0

    # 3. Conviction: Short-window momentum/volume correlation
    # 5d window matches the decay horizon better than 15d
    mid = (h + l) / 2
    adv10 = TS_MEAN(val, 10)
    conviction = TS_CORR(mid, adv10, 5)

    # 4. Alpha Synthesis: Amplify gap, gate microstructure with volatility
    # ZSCORE ensures component importance is balanced correctly
    raw_signal = (ZSCORE(gap) * 0.7) + (ZSCORE(conviction * spread) * 0.3)

    # 5. Smoothing: 5d EMA reduces lag to match 1.5d decay horizon
    # Reduces turnover while keeping the signal fresh
    smoothed = EMA(raw_signal, 5)

    # Return cross-sectional rank for stable beta-neutral book construction
    return RANK(smoothed)