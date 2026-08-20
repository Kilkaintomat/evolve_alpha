from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Flow Proxy: Capture volume-price divergence using a 20-bar window
    # ZSCORE standardizes input to prevent outliers from dominating the signal
    flow_proxy = ZSCORE(CORR(ret, vol, 20))

    # 2. Volatility-Adjusted VWAP Pressure
    # Parkinson range normalizes pressure by intraday realized volatility
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
    vwap_pressure = ZSCORE(((close / vwap) - 1) / vol_adj)

    # 3. Overnight Gap: Incorporate information from non-trading hours
    # Normalized to maintain cross-sectional stability
    overnight_gap = ZSCORE((open_p / close.shift(1)) - 1)

    # 4. Composite Signal: Multiplicative interaction of flow, pressure, and gap
    # Interaction targets persistent microstructure anomalies and overnight information
    raw_signal = flow_proxy * vwap_pressure + overnight_gap

    # 5. Temporal Smoothing: Apply 40-bar DECAYLINEAR to stabilize ranks
    # Increased window to 40 bars to reduce turnover and meet the regularizer constraint
    smoothed = DECAYLINEAR(raw_signal, 40)

    # 6. Final cross-sectional ranking
    # SIGNEDPOWER(2) emphasizes extreme tails for better ranking discrimination
    # RANK ensures the result is stable for the beta-neutral projection subspace
    return RANK(SIGNEDPOWER(smoothed, 2))