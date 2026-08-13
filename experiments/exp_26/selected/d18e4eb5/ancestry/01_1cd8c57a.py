from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack wide data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure: Price divergence from VWAP (mean reversion)
    # Divergence from value-weighted fair price is a robust short-term signal
    price_pressure = -(c - vwap) / (c + 1e-9)

    # 2. Liquidity-weighted Momentum: Volume-weighted return trend
    # Weighting returns by volume captures the conviction behind moves
    vw_trend = EMA(ret * vol, 30) / (EMA(vol, 30) + 1e-9)

    # 3. Path Quality: Volatility scaling using Parkinson range volatility
    # High-range volatility indicates noisy price action; we dampen such regimes
    parkinson_vol = (high / low).apply(np.log).pow(2).rolling(20).mean().pow(0.5)
    
    # Combined signal construction
    # Using addition to avoid the rigidity of a pure multiplicative model
    raw = (price_pressure + vw_trend) / (parkinson_vol + 1e-9)

    # 4. Robust Normalization: Quantile-based transformation
    # Quantile mapping is less sensitive to extreme outliers than ZSCORE
    factor = raw.rank(axis=1, pct=True)

    # 5. Smoothing for Stability: Longer EMA to reduce signal churn
    # This balances responsiveness with the turnover reduction required for alpha persistence
    return EMA(factor, span=40)