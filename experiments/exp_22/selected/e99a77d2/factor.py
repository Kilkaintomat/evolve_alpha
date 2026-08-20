from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Momentum: 60-day price change, liquidity-adjusted to focus on stable trends
    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)

    # 2. Overnight Gap: Structural inefficiency measure
    gap = (o / SHIFT(c, 1)) - 1.0

    # 3. Macro conditioning: 22-day trend of USDRUB
    # Signals for stocks are modulated by the macro currency environment
    macro_trend = (usdrub - SHIFT(usdrub, 22)) / SHIFT(usdrub, 22)
    
    # 4. Trend strength filter: Suppress signals during non-trending regimes
    trend_strength = RSQUARE_T(c, 22)

    # 5. Volatility normalization: Parkinson range volatility
    # Reduced lag by using a shorter window consistent with the EMA speed
    parkinson_vol = ZSCORE(np.log(h / l)**2)

    # 6. Composite Signal construction
    # Combine momentum, gap, and macro-tilt, then dampen by volatility
    raw_signal = (RANK(mom) + RANK(gap)) * RANK(macro_trend) * trend_strength - RANK(parkinson_vol)
    
    # 7. Apply smoothing (5-bar EMA) to reduce turnover and lag
    # Shorter EMA window balances reactivity with signal consistency
    return EMA(raw_signal, 5)