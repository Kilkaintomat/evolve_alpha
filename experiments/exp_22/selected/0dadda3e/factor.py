from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)

    # 1. Microstructure: Volume-scaled Price-VWAP deviation for liquidity pressure.
    dev = (c - vwap) / (vwap + 1e-9)
    liquidity_dev = dev * turnover

    # 2. Information diffusion: Overnight gap component scaled by volatility.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = gap / (TS_STD(ret, 20) + 1e-9)

    # 3. Macro-trend component: 20-bar ROC to capture persistent price trends.
    # This balances the short-term reversal mechanism.
    trend = (c / c.shift(20).replace(0, 1e-9)) - 1.0

    # 4. Parkinson Volatility: Robust intraday risk estimate.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 40)

    # 5. Composite signal construction.
    # Using weighted signals to capture both mean reversion (liquidity_dev) and momentum (trend).
    raw_signal = (0.3 * (-liquidity_dev) + 0.3 * gap_signal + 0.4 * trend) / (vol_dampener + 1e-9)

    # 6. Smoothing: Apply DECAYLINEAR (25-day window) to improve signal stability.
    # A longer 25-day window specifically targets the high turnover penalty.
    smoothed_signal = DECAYLINEAR(raw_signal, 25)

    # 7. Final Ranking: Cross-sectional normalization for the long-only book.
    return RANK(smoothed_signal)