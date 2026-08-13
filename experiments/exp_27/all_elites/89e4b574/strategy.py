from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Flow Proxy: Shortened 12-day return-turnover correlation
    # Increased responsiveness by shortening from 30 to 12 days
    flow = CORR(ret, val, 12)

    # 2. VWAP Pressure: Intraday microstructure signal
    # Captures short-term price pressure relative to institutional execution
    pressure = (close - vwap) / (close + 1e-9)

    # 3. Non-linear interaction: Pressure * sign of flow
    # Isolates price pressure consistent with institutional flow direction
    # This interaction reduces noise compared to linear summation
    raw_signal = pressure * SIGN(flow)

    # 4. Temporal Smoothing: 15-bar DECAYLINEAR window
    # Drastically reduced to improve signal decay horizon and reduce autocorrelation
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Final cross-sectional ranking
    # RANK ensures signal stability for beta-neutral projection
    return RANK(smoothed)