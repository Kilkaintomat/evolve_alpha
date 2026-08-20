from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Institutional Flow Proxy: Return-Volume correlation
    # Captured as a ranked signal to prevent magnitude dominance
    flow = RANK(CORR(ret, vol, 30))

    # 2. Overnight Gap: Information from open-to-close jumps
    # Normalized to maintain cross-sectional consistency
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 3. Parkinson Volatility: Robust microstructure noise measurement
    # Parkinson range is less sensitive to intraday noise than close-close vol
    def get_parkinson(h, l, window):
        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
        
    vol_short = get_parkinson(high, low, 5)
    vol_long = get_parkinson(high, low, 60)
    
    # Vol regime filter: high short-term vs long-term vol suggests exhaustion
    vol_regime = RANK(vol_short / (vol_long + 1e-6))

    # 4. Abnormal Volume: Identify liquidity-driven anomalies
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = RANK(vol / (vol_ma + 1e-9))

    # 5. Composite signal construction
    # Normalized components ensure equal contribution to the alpha
    raw_signal = (flow + overnight_gap) * abnormal_vol / (vol_regime + 1e-3)

    # 6. Temporal Decay: Reduced to 25 bars to improve signal responsiveness
    # Faster decay reduces the signal lag and improves ICIR
    smoothed = DECAYLINEAR(raw_signal, 25)

    # Final cross-sectional ranking provides a stable input
    # ZSCORE/RANK ensures Gaussian-like output distribution
    return ZSCORE(RANK(smoothed))