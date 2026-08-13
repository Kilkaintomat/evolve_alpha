from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, ZSCORE, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Volatility-normalized VWAP-close divergence
    # Parkinson range volatility adapts to intraday noise, preventing signal outliers
    log_range = np.log(high / (low + 1e-9))
    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
    pressure = -(c - vwap) / (c * (parkinson_vol + 1e-9))

    # 2. Liquidity-Sensitive Trend: Correlation of return and volume
    # Measures conviction-based institutional flow persistence
    conviction = CORR(ret, vol, 40)

    # 3. Macro-Regime Gate: Market trend volatility adaptation
    # Uses the standard deviation of market returns to dampen signals in volatile/unstable regimes
    mkt_vol = mkt_ret.rolling(60).std()
    regime_gate = 1.0 / (1.0 + mkt_vol)

    # 4. Composite Alpha Generation
    # Combining pressure and conviction creates a multi-layered signal that is less prone to style replication
    raw_signal = (RANK(pressure) + RANK(conviction)) * regime_gate

    # 5. Signal Smoothing
    # Targeted smoothing reduces signal churn to align with turnover regularizer
    smoothed = EMA(raw_signal, 60)

    # Return ZSCORE to ensure a stationarized cross-sectional distribution for the B2 projection
    return ZSCORE(smoothed)