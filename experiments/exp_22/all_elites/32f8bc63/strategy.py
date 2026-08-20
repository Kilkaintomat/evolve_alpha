from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing.
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)

    # 1. Microstructure: Volume-scaled Price-VWAP deviation for liquidity pressure.
    dev = (c - vwap) / (vwap + 1e-9)
    liquidity_dev = dev * turnover

    # 2. Microstructure: Amihud liquidity-divergence (20-bar) for microstructure frictions.
    amihud = ret.abs() / vol
    amihud_divergence = amihud - TS_MEAN(amihud, 20)

    # 3. Parkinson Volatility: Robust intraday risk estimate.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 40)

    # 4. Composite signal combining mean-reversion and liquidity-divergence.
    # Inverting signs to capture mean-reversion edges.
    raw_signal = -1.0 * (0.6 * liquidity_dev + 0.4 * amihud_divergence) / (vol_dampener + 1e-9)

    # 5. Smoothing: Apply DECAYLINEAR to improve signal stability and reduce turnover costs.
    # A 5nd window is chosen to balance responsiveness with required autocorrelation improvements.
    smoothed_signal = DECAYLINEAR(raw_signal, 5)

    # 6. Final Ranking: Cross-sectional normalization for the long-only book.
    return RANK(smoothed_signal)