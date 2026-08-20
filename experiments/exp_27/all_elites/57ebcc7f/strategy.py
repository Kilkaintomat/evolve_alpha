from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, ZSCORE, TS_CORR, LOG, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Mechanism 1: VWAP Pressure (Microstructure liquidity signal)
    # Captures price deviation from volume-weighted execution benchmark
    vwap_pressure = (c / vwap) - 1

    # Mechanism 2: Price-Volume Correlation (Flow-driven alpha)
    # Measures the coherence between return and volume shocks over a 60-day window
    pr = c / SHIFT(c, 1)
    vr = LOG(v / SHIFT(v, 1) + 1.0)
    pv_corr = TS_CORR(pr, vr, 60)

    # Combine signals: weight liquidity pressure and volume-price flow
    # Using ZSCORE to normalize scales before linear combination
    combined = ZSCORE(vwap_pressure) + ZSCORE(pv_corr)

    # Apply 60-day linear decay to prioritize newer information while maintaining persistence
    # This reduces signal churn (improves turnover penalty) compared to static volatility
    smoothed = DECAYLINEAR(combined, 60)

    # Final cross-sectional rank to ensure the output is a robust, beta-neutral-ready alpha
    return RANK(smoothed)