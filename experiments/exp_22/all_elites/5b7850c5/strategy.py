from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Volume-Price Divergence (OBV-like): Captures institutional flow
    # Use correlation of return and volume changes to identify trend conviction
    v_change = v / v.shift(1) - 1.0
    conviction = CORR(ret, v_change, 20)

    # 2. Sentiment component: Gap conditioned by relative volume
    # Differentiates news-gaps from liquidity noise
    gap = (o / prev_c) - 1.0
    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
    sentiment = RANK(gap) * RANK(rel_vol)

    # 3. Microstructure: Normalized reversal component
    # Using ZSCORE for better cross-sectional stability
    reversal = -ZSCORE((c / o) - 1.0)

    # 4. Volatility Dampener: Parkinson range as noise filter
    # Consistent with structural alpha requirements
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (1.0 + RANK(EMA(parkinson, 21)))

    # 5. Composite signal: Combine conviction, sentiment, and reversal
    # Aggregated signal refined by volatility dampener
    raw_signal = (0.5 * conviction + 0.3 * sentiment + 0.2 * reversal) * vol_dampener

    # 6. Smoothing: Increase window to 42 to reduce turnover and meet target autocorrelation
    # Higher window ensures signal stability against short-term microstructure noise
    smoothed_signal = DECAYLINEAR(raw_signal, 42)
    
    return RANK(smoothed_signal)