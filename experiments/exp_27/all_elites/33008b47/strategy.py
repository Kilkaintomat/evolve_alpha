from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    c_prev = c.shift(1)

    # Parkinson volatility for robust intraday normalization
    # Use 20-bar window for faster regime sensitivity compared to 60-bar
    parkinson_vol = (((np.log(h) - np.log(l))**2) / (4 * np.log(2))).rolling(20).mean().apply(np.sqrt) + 1e-9

    # 1. Microstructure: Normalized VWAP deviation
    vwap_pressure = ((c - vwap) / (c + 1e-9)) / parkinson_vol

    # 2. Institutional Conviction: Flow conviction (Vol-shock adjusted correlation)
    # Shortened window (10) captures transient momentum more effectively
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 10)

    # 3. Overnight Risk Premia: Intraday gap reflection
    gap = ((o / c_prev.clip(lower=1e-6)) - 1.0) / parkinson_vol

    # 4. Composite Alpha Generation: Rank-based interaction avoids scalar magnitude bias
    # The rank-based approach ensures each signal contributes to the cross-sectional ordering
    signal_base = RANK(vwap_pressure) + RANK(gap)
    raw_signal = RANK(signal_base) * RANK(flow_conviction)

    # 5. Temporal Smoothing: Apply RANK to preserve cross-sectional structure while reducing noise
    # ZSCORE ensures stable distribution for beta-neutral projection
    return ZSCORE(RANK(raw_signal))