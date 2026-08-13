from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Volume-Price Divergence (OBV-style): Exploit institutional money flow
    # Correlation between price return and volume helps identify accumulation phases
    volume_flow = CORR(ret, v, 20)
    
    # 2. Sentiment: Multiplicative interaction between overnight gap and relative volume
    # High relative volume on gaps indicates conviction rather than retail noise
    gap = (o / prev_c) - 1.0
    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
    sentiment = RANK(gap) * RANK(rel_vol)

    # 3. Intraday Reversal: Captures mean-reversion pressure via ZSCORE of returns
    # Use open-to-close return to focus on intraday sentiment decay
    reversal = -ZSCORE((c / o) - 1.0)

    # 4. Volatility Dampener: Parkinson range as a proxy for idiosyncratic risk
    # Damping signals in high-volatility regimes protects against tail events
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (1.0 + RANK(EMA(parkinson, 21)))

    # 5. Composite Structural Alpha
    # Combine volume-price divergence, reversal, and sentiment with volatility damping
    raw_signal = (volume_flow + sentiment + reversal) * vol_dampener

    # 6. Signal Smoothing: Increased window (42 bars) to reduce turnover regularizer penalty
    # Longer window forces the strategy to focus on persistent, multi-day alpha signals
    smoothed_signal = DECAYLINEAR(raw_signal, 42)
    
    return RANK(smoothed_signal)