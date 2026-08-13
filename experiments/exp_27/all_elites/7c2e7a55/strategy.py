from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, TS_STD, SHIFT, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure: Volume-weighted price-to-VWAP divergence
    # Measures liquidity pressure; close relative to VWAP identifies potential mean-reversion
    # We scale by volume to ensure price moves are backed by actual trading activity
    vol_ma = TS_MEAN(volume, 20)
    vwap_pressure = (close / vwap - 1) * (volume / (vol_ma + 1e-6))
    
    # 2. Overnight information risk: Gap signal
    # Normalize gap by a 10-day Parkinson range to reflect recent intraday liquidity constraints
    # Parkinson range is a more robust estimator of range-based volatility
    parkinson_vol = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(parkinson_vol, 10).pow(0.5) + 1e-6
    gap = ((open_p / SHIFT(close, 1)) - 1) / vol_adj
    
    # 3. Hybrid Alpha construction
    # Merge microstructure and gap components; non-linear interaction allows for regime filtering
    raw_signal = vwap_pressure + gap

    # 4. Temporal smoothing (126-day DECAYLINEAR)
    # Increase decay window to 126 bars to reduce turnover and churn, aligning with institutional holding periods
    smoothed_signal = DECAYLINEAR(raw_signal, 126)

    # 5. Final normalization
    # ZSCORE/RANK ensures the factor is well-behaved for the beta-neutral projection
    return ZSCORE(RANK(smoothed_signal))