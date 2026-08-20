from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, IMAX, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap: capture idiosyncratic sentiment
    gap = (o - c.shift(1)) / c.shift(1).replace(0.0, np.nan)

    # 2. Structural Momentum: 30-day IMAX to identify persistent trends
    trend = IMAX(h, 30) / 30.0

    # 3. Microstructure: relative liquidity pressure via close/vwap deviation
    micro = (c / vw.replace(0.0, np.nan)) - 1.0

    # 4. Long-term trend anchor: 252-day price change to improve recency/consistency
    long_trend = (c / c.shift(252)) - 1.0

    # 5. Parkinson Volatility: robust intraday spread-based normalization
    # Using TS_MEAN(60) to provide stable regime-based volatility scaling
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (TS_MEAN(parkinson, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)

    # 6. Macro-regime filter: 60-day correlation with USDRUB
    # Multiplicative factor to isolate stocks sensitive to FX shocks
    fx_regime = TS_CORR(ret, usdrub.reindex_like(ret), 60)

    # 7. Composite signal: Combine components with macro-regime tilt
    # Using rank-based weighting ensures components contribute equally to the cross-section
    raw_signal = (RANK(trend) + RANK(gap) - RANK(micro) + RANK(long_trend)) * vol_scaler * fx_regime

    # 8. Smooth signal with DECAYLINEAR (80 bars) to minimize turnover
    # Increased window to 80 to further reduce churn and regularize fitness
    return DECAYLINEAR(raw_signal, 80)