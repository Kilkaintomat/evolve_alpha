from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA, TS_RANK, TS_MEAN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Institutional Flow Proxy: Rank-based Correlation
    # Use rank-based correlation to improve stability and reduce sensitivity to outliers
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    flow = TS_RANK(CORR(resid_ret, val, 20), 20)

    # 2. Turnover-Weighted VWAP Pressure
    # Weight volume-weighted pressure by turnover to focus on periods of high institutional activity
    pressure = ((close - vwap) / (close + 1e-9)) * turnover

    # 3. Macro-Conditioned Tilt
    # Use the 20-bar trend of Brent to scale the signal conviction
    macro_tilt = TS_MEAN(DELTA(brent, 1), 20)

    # 4. Multiplicative Ensemble
    # Combine flow and pressure with macro tilt scaling
    raw_signal = ZSCORE(flow) * ZSCORE(pressure) * macro_tilt

    # 5. Temporal Smoothing
    # Moderate decay window balances responsiveness with signal persistence
    smoothed = DECAYLINEAR(raw_signal, 40)

    # Return ZSCORE for beta-neutral projection compatibility
    return ZSCORE(smoothed)