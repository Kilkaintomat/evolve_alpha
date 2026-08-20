from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Institutional Flow: Return-Volume correlation captures participation bias
    flow = CORR(ret, vol, 30)

    # 2. Institutional Exhaustion: VWAP deviation captures execution slippage
    vwap_exhaustion = (close / (vwap + 1e-9) - 1)

    # 3. Overnight Gap: Incorporating information from open-to-close jumps
    overnight_gap = (open_p / close.shift(1) - 1)

    # 4. Parkinson Volatility: Robust microstructure noise measurement for scaling
    parkinson_vol = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(30).mean().pow(0.5) + 1e-6

    # 5. Abnormal Volume: Identify liquidity-driven anomalies using cross-sectional rank
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = RANK(vol / (vol_ma + 1e-9))

    # 6. Composite Signal: Flow interaction with liquidity, gaps, and volatility scaling
    # The interaction captures institutional drift while normalizing by volatility
    raw_signal = (flow + vwap_exhaustion + overnight_gap) * abnormal_vol / vol_adj

    # 7. Temporal Decay: Extended to 90 bars to optimize turnover and stabilize Alpha
    # Reduces high-churn components for consistent beta-neutral projection
    smoothed = DECAYLINEAR(raw_signal, 90)

    # Final cross-sectional ranking provides a stable input for the B2 book
    # ZSCORE/RANK ensures Gaussian-like output distribution
    return ZSCORE(RANK(smoothed))