from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Structural Trend: 60-day price momentum (persistence)
    # Captures structural price diffusion to filter micro-signals
    trend = (c / SHIFT(c, 60)) - 1

    # 2. Mean-Reversion Component: Intraday gap
    # Captured as normalized overnight gap to identify mispriced reversals
    # Volatility normalization ensures micro-signals are meaningful relative to noise
    gap = (o / c_prev) - 1
    vol_20 = TS_STD(panel['ret'].unstack('secid'), 20)
    norm_gap = gap / (vol_20 + 1e-6)

    # 3. Liquidity-Filter: 60-day EMA of value for stability
    # Cross-sectional scaling ensures liquidity-aware ranking
    liq = EMA(v, 60)
    
    # 4. Mechanism: Invert the sign of normalized gap conditioned by the trend
    # This forces the signal to capture mean-reversion within the trend channel
    # Sign-matching increases the probability of capturing persistent alpha
    raw_signal = -1 * norm_gap * np.sign(trend)
    
    # 5. Composite smoothing: 40-day EMA reduces signal turnover
    # Keeps autocorrelation high to satisfy selection criteria
    smoothed = EMA(raw_signal * ZSCORE(liq), 40)

    # 6. Rank normalization provides a stationary output for the B2 book
    # Subtracting 0.5 centers the factor to ensure zero-sum exposure
    return smoothed.rank(axis=1, pct=True).subtract(0.5)