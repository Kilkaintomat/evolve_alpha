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

    # 1. Flow Proxy: Capture institutional participation via volume-return connection
    # ZSCORE ensures component contribution is balanced before interaction
    flow_proxy = ZSCORE(CORR(ret, vol, 20))

    # 2. Volatility-Adjusted VWAP Pressure
    # Normalized by Parkinson volatility to highlight execution-driven dislocations
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
    vwap_pressure = ZSCORE(((close / vwap) - 1) / vol_adj)

    # 3. Regime-Conditional Gap: Normalize gap by recent volatility
    # Only gaps occurring within normal volatility bounds are considered high-signal
    raw_gap = (open_p / close.shift(1)) - 1
    gap_std = TS_STD(raw_gap, 20)
    overnight_gap = ZSCORE(raw_gap / (gap_std + 1e-9))

    # 4. Composite Signal Construction
    # Multiplicative interaction targets microstructure anomalies modulated by overnight sentiment
    # Combining components with ZSCORE normalization ensures consistent signal scaling
    raw_signal = (flow_proxy * vwap_pressure) + overnight_gap

    # 5. Temporal Smoothing: Apply 40-bar DECAYLINEAR
    # Extended window reduces signal turnover and improves rank autocorrelation (aiming for > 0.9)
    # This directly addresses the turnover_reg penalty observed in previous iterations
    smoothed = DECAYLINEAR(raw_signal, 40)

    # 6. Final cross-sectional ranking
    # Centered ranking via ZSCORE(RANK) ensures the beta-neutral projection remains stable
    return ZSCORE(RANK(smoothed))