from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure component: VWAP divergence scaled by volatility
    # Measures intraday execution pressure vs. price noise
    range_vol = ((h - l) / (c + 1e-9)).rolling(20, min_periods=5).mean()
    pressure = (c - vw) / (c + 1e-9)
    micro_signal = pressure / (range_vol + 1e-6)

    # 2. Mechanism expansion: Overnight gap signal
    # Captures institutional overnight price discovery
    gap_signal = (o - c_prev) / (c_prev + 1e-9)

    # Combine signals
    raw_combined = micro_signal + gap_signal

    # 3. Residualization: Remove market beta component
    # Ensures the signal focuses on idiosyncratic alpha (addresses B2 performance issues)
    beta = REGBETA(raw_combined, mkt, 250)
    resid_signal = raw_combined - beta.shift(1) * mkt

    # 4. Smoothing: Reduce window to 20 to capture faster signal decay
    # Prevents saturation (autocorr=1.0) and increases responsiveness
    smoothed_signal = DECAYLINEAR(resid_signal, 20)

    # Return cross-sectional ranking
    return RANK(smoothed_signal)