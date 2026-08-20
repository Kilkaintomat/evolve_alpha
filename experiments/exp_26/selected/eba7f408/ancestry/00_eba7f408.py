from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_SUM, REGBETA, DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutral residual return
    # Removes market direction to focus on stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Normalized Price-to-VWAP divergence
    # Identifies short-term price pressure relative to volume-weighted fair value
    pressure = (close - vwap) / (close + 1e-9)

    # 3. Abnormal volume: liquidity shock proxy
    # Compares current volume to 60-day average to weight the pressure signal
    avg_vol = TS_SUM(volume, 60) / 60
    abnormal_vol = volume / (avg_vol + 1e-9)

    # 4. Composite signal generation
    # Combine idiosyncratic residual returns with volume-weighted price pressure
    # Pressure is mean-reverting (negative sign), resid_ret is trend-following
    raw_signal = ZSCORE(resid_ret) - ZSCORE(pressure) * ZSCORE(abnormal_vol)

    # 5. Temporal stability and turnover reduction
    # Use DECAYLINEAR with a 20-bar window to reduce signal churn 
    # and improve the rank autocorrelation profile for better fitness
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    return RANK(smoothed_signal)