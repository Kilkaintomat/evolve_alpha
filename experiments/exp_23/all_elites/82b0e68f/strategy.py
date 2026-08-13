from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_MEAN, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure calculations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate Parkinson Range Volatility: (log(H/L))^2
    # Captures intraday volatility without the bias of open-to-close gaps
    parkinson = np.log(h / (l + 1e-9)) ** 2

    # Calculate Amihud illiquidity proxy: absolute return / volume
    # This highlights price sensitivity to volume, a key microstructure friction
    amihud = ret.abs() / (v + 1e-6)

    # Combine microstructure signals and normalize by liquidity
    # We look for high-volatility, high-illiquidity scenarios where anomalies persist
    micro_signal = parkinson * amihud

    # Apply heavy smoothing to reduce rank churn
    # DECAYLINEAR over 60 bars captures persistent behavioral biases rather than noise
    smoothed = DECAYLINEAR(micro_signal, 60)

    # Final cross-sectional normalization ensures the factor is pure Alpha
    # ZSCORE removes cross-sectional scale biases
    return ZSCORE(smoothed)