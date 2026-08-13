from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primary price and volume primitives for cross-section
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)
    
    # USDRUB trend as a macro regime filter to adjust risk appetite
    usdrub = panel['usdrub'].unstack('secid')
    macro_trend = RANK(SLOPE_T(usdrub, 10))

    # 1. Microstructure Sentiment: Multiplicative interaction between overnight gap and rel_vol
    # Overlap of large gaps and high vol indicates institutional conviction
    gap = (o / prev_c) - 1.0
    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
    sentiment = RANK(gap) * RANK(rel_vol)

    # 2. Intraday Reversal: Captures mean-reversion pressure
    # ZSCORE makes it robust and scale-invariant
    reversal = -ZSCORE((c / o) - 1.0)

    # 3. Volatility Dampener: Parkinson range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (1.0 + RANK(EMA(parkinson, 21)))

    # 4. Multiplicative Structural Alpha
    # Incorporate macro_trend to scale signal weight based on recent FX market volatility
    raw_signal = (sentiment + reversal) * vol_dampener * (1.0 + 0.5 * macro_trend)

    # 5. Signal Smoothing with reduced decay
    # Window of 10 bars balances signal persistence and turnaround costs
    smoothed_signal = DECAYLINEAR(raw_signal, 10)
    
    return RANK(smoothed_signal)