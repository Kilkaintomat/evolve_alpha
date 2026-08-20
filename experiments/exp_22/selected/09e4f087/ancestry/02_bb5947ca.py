from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, IMAX, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # 1. Overnight Gap: capture idiosyncratic sentiment
    gap = (o - c.shift(1)) / c.shift(1).replace(0.0, np.nan)

    # 2. Structural Momentum: 30-day IMAX to identify persistent trends
    trend = IMAX(h, 30) / 30.0

    # 3. Microstructure: relative liquidity pressure via close/vwap deviation
    micro = (c / vw.replace(0.0, np.nan)) - 1.0

    # 4. Long-term trend anchor: improve martin_recency by incorporating 252-day price change
    long_trend = (c / c.shift(252)) - 1.0

    # 5. Parkinson Volatility: robust intraday spread-based normalization
    # Using TS_MEAN instead of EMA(40) to reduce high-frequency noise in normalization
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (TS_MEAN(parkinson, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)

    # 6. Composite signal: Combine components with long-term trend anchor
    # Using rank-based weighting ensures components contribute equally to the cross-section
    raw_signal = (RANK(trend) + RANK(gap) - RANK(micro) + RANK(long_trend)) * vol_scaler

    # 7. Smooth signal with DECAYLINEAR (60 bars) to minimize turnover
    # Increased window reduces signal churn, improving the fitness regularizer
    return DECAYLINEAR(raw_signal, 60)