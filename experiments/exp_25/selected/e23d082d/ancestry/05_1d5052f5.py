from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to avoid full-history operations and maintain cross-sectional alignment
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # Microstructure component: price versus VWAP
    # Captures liquidity imbalance; positive values indicate exhaustion
    pressure = (c - v) / c

    # Overnight gap component: capturing microstructure friction at open
    # This provides a non-momentum source of alpha
    gap = (o - c.shift(1)) / c.shift(1)

    # Short-term reversal component
    # Standardizing momentum-flip over 5 days to ensure cross-sectional consistency
    reversal = -1.0 * r.rolling(5).apply(lambda x: (x.iloc[-1] / x.iloc[0]) - 1.0)

    # Volatility scaling: Parkinson Range (High/Low) volatility
    # Better estimates intraday noise and volatility than simple standard deviation
    parkinson_vol = (h / l).rolling(20).apply(lambda x: (x**2).mean()**0.5)

    # Combine signals with ZSCORE normalization per component
    # We apply ZSCORE to balance the impact of pressure, gap, and reversal anomalies
    combined = ZSCORE(pressure) + ZSCORE(gap) + ZSCORE(reversal)

    # Normalize by Parkinson volatility to penalize noisy/high-risk names
    # This stabilizes the factor across high-volatility regimes
    signal = combined / (parkinson_vol + 1e-9)

    # Final ranking for cross-sectional signal
    # Using EMA(10) to balance signal decay and turnover costs
    return RANK(EMA(ZSCORE(signal), 10))