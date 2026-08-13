from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for microstructure and liquidity analysis
    c = panel['adj_close'].unstack('secid')
    c_prev = c.shift(1)
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Alpha: Volume-weighted drift + overnight gap
    # Captured as price drift (c/o) and overnight gap (o/c_prev) to identify conviction shifts
    intra_drift = (c / o) - 1.0
    gap = (o / c_prev) - 1.0
    # EMA-based VWAP component to capture liquidity-weighted momentum
    conviction = EMA(ret * v, 60) / (EMA(v, 60) + 1e-9)
    micro_signal = (intra_drift + 0.5 * gap) * conviction

    # 2. Alpha Synthesis & Smoothing
    # Increase DECAYLINEAR window to 180 to reduce turnover and align with longer-term signals
    smoothed_alpha = DECAYLINEAR(micro_signal, 180)

    # 3. Beta-Neutralization
    # Use a longer 252-day window for more stable beta estimates to reduce residual noise
    beta = REGBETA(ret, mkt, 252)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)

    # 4. Volatility Scaling with EMA Smoothing
    # Use EMA-smoothed Parkinson range to dampen volatility denominator noise
    parkinson_raw = (np.log(h) - np.log(l))**2
    parkinson_vol = EMA(parkinson_raw, 60).pow(0.5)
    final_signal = neutral_alpha / (parkinson_vol + 1e-9)

    # Final cross-sectional normalization for cross-sectional stationarity
    return ZSCORE(final_signal)