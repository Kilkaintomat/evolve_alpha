from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using adj_close for momentum and close/open for gap analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    shifted_c = c.shift(1)

    # 1. Trend component: Position relative to 30-day range
    # Captures price momentum within a normalized range for cross-sectional stability
    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
    trend_pos = (c - TS_MIN(l, 30)) / rng
    
    # 2. Microstructure component: Close relative to VWAP
    # Captures short-term mean-reverting pressure
    pressure = c / vwap

    # 3. Overnight Gap Component: Capture the open-to-close inefficiency
    # Adding this component to capture structural gap anomalies
    gap = (o / shifted_c) - 1.0
    
    # 4. Volatility normalization: Parkinson range volatility
    # Reactive 10-bar window improves responsiveness to lottery-like risk
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_norm = EMA(parkinson_vol, 10).pow(0.5)
    
    # Combine signals: Use RANK for robustness
    # Signal = (Trend - Pressure + Gap) / Volatility
    raw_signal = (RANK(trend_pos) - RANK(pressure) + RANK(gap)) / (vol_norm + 1e-9)
    
    # 5. Sharpen tails using SIGNEDPOWER to improve RankIC
    # Non-linear scaling boosts the separation of extreme tails
    sharpened_signal = SIGNEDPOWER(raw_signal, 2)
    
    # 6. Smoothing: EMA(20) to manage turnover and improve persistence
    # This balances consistency with reactivity as per lineage intelligence
    return ZSCORE(EMA(sharpened_signal, 20))