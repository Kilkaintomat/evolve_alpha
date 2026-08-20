from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, EMA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_lag = c.shift(1)
    
    # Capture cross-sectional overnight gap vs intraday drift
    # Standardizing these components allows for balanced signal interaction
    gap = (o - c_lag) / (c_lag + 1e-9)
    intra = (c / o) - 1.0
    
    # Volume-Weighted Trend provides a measure of institutional conviction
    # Using 40d EMA ensures we track medium-term trend quality
    vw_trend = EMA(ret * v, 40) / (EMA(v, 40) + 1e-9)
    
    # Alpha construction: Combine reversal-based components with trend conviction
    # Signs are chosen based on historical microstructure mean-reversion anomalies
    raw_signal = -RANK(gap) - RANK(intra) + RANK(vw_trend)
    
    # Smoothing: 252 bars reduces signal churn significantly (turnover_reduction)
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # Regime filtering: Scale signal intensity by long-term market volatility rank
    # This dampens signals when market-wide uncertainty is at historical peaks
    mkt_vol = mkt_ret.rolling(20).std()
    regime_gate = 1.0 - TS_RANK(mkt_vol, 252)
    
    # Apply gate and standardize cross-sectionally for stable B2 projection
    final_signal = smoothed_signal * regime_gate
    
    return ZSCORE(final_signal)