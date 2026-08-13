from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = panel['close'].unstack('secid').shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Combined Intraday and Overnight signals
    # Intraday: price divergence from VWAP
    vwap_pressure = (c / vwap) - 1
    # Overnight: gap component to capture market-open information diffusion
    gap = (o / cp) - 1
    
    # 2. Parkinson Volatility: robust measure of daily range dispersion
    # Using a 60-day window to provide a more stable volatility baseline
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 60).pow(0.5)

    # 3. Abnormal Volume: Log-transformed to dampen extreme spikes
    # Captures significant liquidity events while limiting outlier sensitivity
    vol_mean = TS_MEAN(vol, 60)
    abnormal_vol = np.log1p(vol) / np.log1p(vol_mean + 1e-9)

    # 4. Hybrid Signal Construction
    # Combining pressure components, scaled by abnormal volume and normalized by volatility
    raw_signal = ((vwap_pressure + gap) * abnormal_vol) / (vol_adj + 1e-6)

    # 5. Signal Smoothing: 40-bar DECAYLINEAR
    # Adjusted from 60 to 40 to enhance responsiveness to short-term microstructure anomalies
    smoothed = DECAYLINEAR(raw_signal, 40)

    # FINAL: Cross-sectional stability for beta-neutral projection
    # Using ZSCORE of RANK to maintain a uniform distribution for B2 book construction
    return ZSCORE(RANK(smoothed))