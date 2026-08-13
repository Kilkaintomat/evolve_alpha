from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Improved Microstructure: (c-l)/(h-l) distance from day-low
    # This is a more robust measure of price-range positioning than distance from vwap
    range_pos = (c - l) / (h - l + 1e-9)
    micro_signal = ZSCORE(range_pos)

    # 2. Residual Performance: 30-day dynamic beta neutralization
    # Tighter window (30d) tracks rapid shifts in systemic correlation
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Path Quality: Rank of Parkinson range as a stability scaler
    # Penalizes names with highest relative daily price volatility
    parkinson = np.log(h / (l + 1e-9))**2
    stability_scaler = 1.0 - 0.5 * RANK(parkinson.rolling(20).mean())

    # 4. Signal Synthesis
    # Combine residuals and microstructure with stability scaling
    base_alpha = res_ret + 0.3 * micro_signal
    conditioned_alpha = base_alpha * stability_scaler
    
    # 5. Turnover Control: Introduce small autocorrelation penalty in smoothing
    # Using a 20-day EMA and subtracting a small portion of past signal rank correlation
    smoothed = EMA(conditioned_alpha, 20)
    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 5)
    final_signal = smoothed - 0.2 * RANK(signal_autocorr)

    # Return cross-sectional rank
    return RANK(final_signal)