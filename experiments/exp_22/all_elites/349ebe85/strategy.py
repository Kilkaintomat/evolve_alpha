from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure anomaly: Volume-scaled Price-VWAP deviation.
    # Using 10-day rolling mean to increase signal information horizon (fragile insight).
    dev = (c - vwap) / (vwap + 1e-9)
    liquidity_dev = dev * turnover
    smoothed_dev = liquidity_dev / (TS_MEAN(liquidity_dev.abs(), 10) + 1e-9)

    # 2. Adaptive Volatility Dampener: Parkinson range smoothed over 10 days.
    # Faster window improves reaction to liquidity shocks.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 10)

    # 3. Composite Signal: Combining mean-reversion with liquidity weighting.
    # Inverse signal ensures mean-reversion, divided by volatility to normalize risk.
    raw_signal = -1.0 * smoothed_dev / (vol_dampener + 1e-9)

    # 4. Final Ranking with DecayLinear smoothing.
    # Smoothing the signal significantly reduces turnover regularizer penalty 
    # while maintaining responsiveness to recent microstructure anomalies.
    return RANK(DECAYLINEAR(raw_signal, 10))