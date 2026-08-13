from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for signal construction
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Alpha: VWAP-Close divergence (mean reversion)
    # Divergence from volume-weighted fair value captures short-term price pressure
    vwap_divergence = -(c - vw) / (c + 1e-9)

    # 2. Trend Component: 20-day momentum
    # Captures persistence to stabilize signal against noise
    momentum = ret.rolling(20).mean()

    # 3. Macro Filter: USDRUB trend conditioning
    # Adjusts alpha sensitivity based on local currency regimes to improve consistency
    fx_trend = (usdrub / usdrub.shift(20)) - 1
    regime_cond = np.tanh(fx_trend * 10)

    # 4. Composite Signal Synthesis
    # Integrate mean reversion and trend with currency regime adjustment
    raw_signal = (vwap_divergence + 0.5 * momentum) * regime_cond

    # 5. Temporal Smoothing
    # Reduce signal turnover and improve IC decay performance using EMA smoothing
    # EMA span of 20 targets a balance between signal persistence and responsiveness
    smoothed = EMA(raw_signal, span=20)

    # 6. Cross-sectional Ranking
    # Return the ranked signal to ensure cross-sectional stationarity and limit outlier impact
    return RANK(smoothed)