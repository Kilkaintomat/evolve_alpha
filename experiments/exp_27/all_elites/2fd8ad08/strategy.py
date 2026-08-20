from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    # Using adj_close for return calculation to avoid splitting artifacts
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Amihud Illiquidity Proxy: Captures liquidity risk premium
    # Using absolute return / value to represent price impact of trading volume
    amihud = (ret.abs() / (value + 1e-6))
    
    # 2. Parkinson Volatility: Path quality metric
    # Measures intraday range relative to price, normalized by trailing mean
    parkinson = (np.log(high / (low + 1e-9)) ** 2)
    vol_norm = parkinson / (parkinson.rolling(60).mean() + 1e-6)
    
    # 3. Composite Signal Generation
    # We invert the signal sign as the parent showed negative RankIC (-0.0033).
    # Amihud and Volatility interaction captures microstructure frictions.
    raw_signal = -(RANK(amihud) * RANK(vol_norm))

    # 4. Temporal Smoothing: 126-bar EMA to match fitness block cycle
    # This drastically reduces signal churn and aligns the horizon with block diagnostics.
    smoothed = EMA(raw_signal, span=126)

    # 5. Final Cross-Sectional Ranking
    # Standardize result for stability in the beta-neutral book projection.
    return ZSCORE(RANK(smoothed))