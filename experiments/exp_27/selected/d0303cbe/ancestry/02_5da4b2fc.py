from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Flow Proxy: Capture volume-price divergence over a stable 60-bar window
    # Higher window reduces daily noise and aligns with turnover stabilization
    flow_proxy = CORR(ret, vol, 60)

    # 2. Volatility-Adjusted VWAP Pressure
    # Parkinson range provides a more robust volatility measure than simple std
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(60).median().pow(0.5) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj

    # 3. Composite Signal: Multiplicative interaction of flow and adjusted pressure
    # Interaction targets persistent liquidity-driven price anomalies
    raw_signal = flow_proxy * vwap_pressure

    # 4. Temporal Smoothing: Apply EMA(60) to manage turnover and improve signal decay
    # Longer EMA (60) balances responsiveness with the turnover regularizer constraint
    smoothed = EMA(raw_signal, span=60)

    # 5. Final cross-sectional ranking
    # Centering and scaling through RANK and ZSCORE ensures optimal beta-neutral projection
    return ZSCORE(RANK(smoothed))