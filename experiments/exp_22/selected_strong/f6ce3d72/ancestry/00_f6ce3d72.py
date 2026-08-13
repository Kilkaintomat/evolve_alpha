from __future__ import annotations
import pandas as pd
from helper import IMAX, IMIN, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Range-based indicator (Aroon-like logic from Parent 1)
    # Captures price momentum within the 30-day window
    range_factor = (IMAX(h, 30) - IMIN(lo, 30)) / 30

    # 2. Microstructure divergence (VWAP deviation)
    # Captures intraday price pressure (Close vs VWAP)
    # We use ZSCORE to make it cross-sectionally comparable
    divergence = (c - vwap) / vwap
    divergence = ZSCORE(divergence)

    # 3. Liquidity adjustment
    # Scale by volume to ensure alpha is more reliable in liquid names
    # Log-transform volume to handle skewness
    liq_adj = ZSCORE(vol.apply(lambda x: x.add(1).apply(lambda y: 1 if y < 0 else y).apply(lambda val: val**0.5)))

    # Combine the signals
    # Range factor captures long-term trends; divergence captures short-term pressure
    combined = range_factor + 0.5 * divergence * liq_adj

    # 4. Smoothing to reduce turnover
    # EMA with 10-bar window reduces signal churn and improves turnover-adjusted fitness
    smoothed_alpha = EMA(combined, 10)

    return smoothed_alpha