from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Flow Proxy: Capture institutional participation via vol-ret correlation
    # Using ZSCORE to ensure balance before multiplicative interaction
    flow_proxy = ZSCORE(CORR(ret, vol, 20))

    # 2. Volatility-Adjusted VWAP Pressure
    # Shifted to 60-day Parkinson estimation to stabilize regime-specific vol spikes
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(60).median().pow(0.5) + 1e-9
    vwap_pressure = ZSCORE(((close / vwap) - 1) / vol_adj)

    # 3. Regime-Conditional Gap: Normalize gap by 20-day volatility
    raw_gap = (open_p / close.shift(1)) - 1
    gap_std = TS_STD(raw_gap, 20)
    overnight_gap = ZSCORE(raw_gap / (gap_std + 1e-9))

    # 4. Multiplicative Signal Construction
    # Interacting these components requires all three to be signal-aligned rather than additive
    # This forces higher conviction for the beta-neutral book
    raw_signal = flow_proxy * vwap_pressure * overnight_gap

    # 5. Temporal Smoothing: 60-bar DECAYLINEAR
    # Increased smoothing window to reduce signal churn and adapt to liquidity costs
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 6. Final cross-sectional ranking
    # RANK ensures stability and stationarity for beta-neutral projection
    return ZSCORE(RANK(smoothed))