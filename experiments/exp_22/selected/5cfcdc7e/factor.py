from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # Using high, low, close for Parkinson range volatility estimation
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # 1. Overnight Gap Signal: Captures idiosyncratic price discovery
    # Relative to the closing price, this provides an orthogonal alpha component
    gap = (o - c.shift(1)) / c.shift(1)

    # 2. Parkinson Volatility: Replacing TS_STD with a more responsive range-based estimate
    # Parkinson range uses H/L to better capture intraday volatility regimes
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaling = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5 + 1e-9)

    # 3. Microstructure Signal: VWAP/Close deviation
    # Captures liquidity-based pressure; rank-normalized for cross-sectional stability
    micro_signal = (vw / c) - 1.0

    # 4. Composite signal creation & smoothing
    # Combining trend-momentum (IMAX30), gap-discovery, and micro-pressure
    raw_signal = (RANK(IMAX(h, 30) / 30) + RANK(gap) - RANK(micro_signal)) * vol_scaling

    # 5. Decay-smoothing: Doubling the EMA window to 40 bars to reduce turnover.
    # This stabilizes the ranking and addresses the harmful rank autocorrelation observed.
    return EMA(raw_signal, 40)