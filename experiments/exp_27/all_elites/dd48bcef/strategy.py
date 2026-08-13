from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE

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
    # Shorter window focuses on short-term liquidity-providing reversals
    flow_proxy = CORR(ret, vol, 20)

    # 2. Overnight Gap: Capture information from price jumps at the open
    # This adds an independent source of microstructure data to the flow signal
    gap = (open_p / close.shift(1) - 1)

    # 3. Volatility-Adjusted VWAP Pressure
    # Use 20-bar median vol_adj to prevent signal lag during rapid regime shifts
    log_range = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj

    # 4. Composite Signal: Interaction of flow, gap, and pressure
    # Combine the three microstructure components to improve alpha capture
    raw_signal = flow_proxy * vwap_pressure + gap

    # 5. Temporal Smoothing: Apply EMA(20) to manage turnover
    # Shorter EMA balances turnover constraints with increased signal responsiveness
    smoothed = EMA(raw_signal, span=20)

    # 6. Final cross-sectional ranking
    # Centering and scaling through RANK and ZSCORE ensures optimal beta-neutral projection
    return ZSCORE(RANK(smoothed))