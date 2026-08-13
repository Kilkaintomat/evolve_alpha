from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Flow Proxy: Capture volume-price divergence over a 20-bar window
    # Captures short-term liquidity-providing reversals
    flow_proxy = CORR(ret, vol, 20)

    # 2. Volatility-Adjusted VWAP Pressure
    # Normalize pressure by Parkinson realized volatility to dampen noisy regimes
    log_range = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj

    # 3. Volatility-Normalized Overnight Gap
    # Prevents large gaps during high-vol days from dominating the signal
    # Using rolling 20-bar std of daily returns as a volatility proxy
    raw_gap = (open_p / close.shift(1)) - 1
    gap_vol = ret.rolling(20).std() + 1e-9
    norm_gap = raw_gap / gap_vol

    # 4. Composite Signal refinement
    # Interaction targets persistent microstructure anomalies and overnight information
    raw_signal = flow_proxy * vwap_pressure + norm_gap

    # 5. Temporal Smoothing: 30-bar DECAYLINEAR to address high turnover
    # Stability improvement: longer window reduces churn and turnover regularizer penalty
    smoothed = DECAYLINEAR(raw_signal, 30)

    # 6. Final cross-sectional ranking
    # ZSCORE(RANK) ensures the stable distribution for beta-neutral projection
    return ZSCORE(RANK(smoothed))