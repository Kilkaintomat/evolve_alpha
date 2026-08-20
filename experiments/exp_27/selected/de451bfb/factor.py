from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = close.pct_change()

    # 1. Microstructure component: Corwin-Schultz spread proxy
    # Using log range squared as a robust volatility estimator; clip to avoid outliers
    log_range = np.log(high / low).clip(lower=1e-6)**2
    micro_signal = log_range.rolling(20).mean()

    # 2. Volume-based filter to reduce volatility style crowding
    # Normalize volume by 60-day mean to focus on abnormal liquidity activity
    vol_filter = volume / (TS_MEAN(volume, 60) + 1e-9)
    filtered_signal = micro_signal * vol_filter

    # 3. Market regime gate: 40-day return correlation to market
    # Provides sensitivity to market regimes while remaining stable
    regime_gate = CORR(ret, mkt_ret, 40)

    # 4. Composite signal with direction flip
    # Inverting the signal to correct negative IC observations from the parent
    raw_signal = -1.0 * (filtered_signal * (1 + regime_gate))

    # 5. Smoothing: 12-day decay to improve responsiveness
    # Significantly reduced from 120 to preserve short-term alpha information
    smoothed = DECAYLINEAR(raw_signal, 12)

    # 6. Cross-sectional transformation: ZSCORE
    # Preserves relative signal strength for the beta-neutral projection subspace
    return ZSCORE(smoothed)