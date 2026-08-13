from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SLOPE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack wide data: Close, VWAP, Ret, High, Low
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Volatility Normalization: Use 60-day Parkinson range volatility
    # Parkinson vol better captures intraday noise and is more stable over long regimes
    parkinson_vol = (high / low).apply(np.log).pow(2).rolling(60).mean().pow(0.5).replace(0, 1e-12)

    # 2. Trend: Linear slope over 30 days, normalized by Parkinson Vol
    # Normalized slope captures persistent moves while ignoring noise-driven drifts
    trend = (SLOPE_T(c, 30) / c) / parkinson_vol

    # 3. Microstructure: VWAP Pressure (Close/VWAP - 1)
    # Captures liquidity-aware mean reversion, normalized to standard risk units
    vwap_pressure = ((c / vwap) - 1.0) / parkinson_vol

    # 4. Reversal: 1-day return
    # Using a 60-day EMA to smooth signal updates and drastically reduce turnover cost
    reversal = EMA(ret, span=60) / parkinson_vol

    # 5. Composite signal: Blend of trend, mean-reversion, and smoothed reversal
    # Weights selected to balance momentum persistence vs. microstructure correction
    factor = trend - (0.5 * vwap_pressure) - (0.3 * reversal)

    # Final smooth to ensure signal persistence and avoid churn-related turnover charges
    return EMA(factor, span=60)