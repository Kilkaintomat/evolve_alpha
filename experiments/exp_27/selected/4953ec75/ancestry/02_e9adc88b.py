from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Flow Proxy: Capture volume-price divergence over a 20-bar window
    # Shorter window increases responsiveness to regime-specific liquidity shifts
    flow_proxy = CORR(ret, vol, 20)

    # 2. Volatility-Adjusted VWAP Pressure
    # Use Parkinson range to normalize pressure by intraday realized volatility
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj

    # 3. Overnight Gap: Incorporate information from non-trading hours
    # Helps capture initial price discovery moves before active trading
    overnight_gap = (open_p / close.shift(1)) - 1

    # 4. Composite Signal: Multiplicative interaction of flow, pressure, and gap
    # Interaction targets persistent microstructure anomalies and overnight information
    raw_signal = flow_proxy * vwap_pressure + overnight_gap

    # 5. Temporal Smoothing: Apply 15-bar DECAYLINEAR to improve reactivity
    # Shorter decay addresses the turnover issues seen in 60-bar EMA transitions
    smoothed = DECAYLINEAR(raw_signal, 15)

    # 6. Final cross-sectional ranking
    # Standardizing via RANK and ZSCORE ensures the beta-neutral projection is stable
    return ZSCORE(RANK(smoothed))