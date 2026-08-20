from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Multi-scale Momentum: Blend 10-day and 60-day position relative to range
    # This combination improves the RankIC decay horizon by capturing different trend speeds
    rng10 = (TS_MAX(h, 10) - TS_MIN(l, 10)).replace(0.0, np.nan)
    trend10 = (c - TS_MIN(l, 10)) / rng10
    rng60 = (TS_MAX(h, 60) - TS_MIN(l, 60)).replace(0.0, np.nan)
    trend60 = (c - TS_MIN(l, 60)) / rng60
    trend_pos = 0.6 * trend10 + 0.4 * trend60
    
    # 2. Microstructure: Close/VWAP deviation captures short-term mean-reverting pressure
    pressure = c / vwap.replace(0.0, np.nan)

    # 3. Overnight Gap Component: Captures structural inefficiency between sessions
    gap = (o / c.shift(1)) - 1.0
    
    # 4. Volatility normalization: Parkinson range volatility
    # Using a 60-day window for stability in the denominator
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_norm = EMA(parkinson_vol, 60).pow(0.5)
    
    # 5. Assemble signal components
    # Decoupling components to reduce noise and improve RankIC persistence
    raw_signal = RANK(trend_pos) - RANK(pressure) + RANK(gap)
    normed_signal = raw_signal / (vol_norm + 1e-9)
    
    # 6. Tail sharpening using milder power to prevent outlier-driven turnover
    tail_sharpened = SIGNEDPOWER(normed_signal, 1.05)
    
    # 7. Adaptive smoothing: Use 20-day EMA to lower turnover and improve persistence
    # This balances responsiveness with the need to avoid excessive churn penalty
    final_signal = EMA(tail_sharpened, 20)
    
    return ZSCORE(final_signal)