from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = panel['close'].shift(1).unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Overnight Information: Normalized gap return
    # Captures overnight information friction; normalized by recent volatility
    gap = (open_p / prev_close) - 1.0
    gap_vol = TS_STD(ret, 20) + 1e-9
    gap_signal = gap / gap_vol

    # 2. Liquidity Impact: Smoothed Amihud-style measure
    # Uses rolling mean of volume to stabilize denominator and reduce outlier spikes
    abs_ret = ret.abs()
    val_smoothed = TS_MEAN(val, 20) + 1e-9
    amihud = abs_ret / val_smoothed

    # 3. Microstructure Noise: Parkinson range volatility
    # Using 15-day window for regime-adaptive scaling of signal strength
    parkinson_vol = ((np.log(h / (l + 1e-9)) ** 2).rolling(15).mean()) ** 0.5 + 1e-9

    # 4. Aggregation: Combine signals into a Z-scored composite
    # We subtract Amihud to prioritize liquid momentum and add gap for reversal/diffusion
    raw_signal = ZSCORE(gap_signal) - ZSCORE(amihud)
    
    # 5. Volatility Scaling & Smoothing
    # Dampen noise at the cross-sectional level using Parkinson vol and linear decay
    scaled_signal = raw_signal / parkinson_vol
    smoothed_signal = DECAYLINEAR(scaled_signal, 15)

    # Final cross-sectional ranking ensures liquidity-weighted exposure
    return RANK(smoothed_signal)