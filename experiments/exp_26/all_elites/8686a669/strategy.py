from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Momentum: 40-day decay window for residual trend capture
    # Using vol-adjusted returns to penalize unstable/volatile stocks
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Intraday Pressure: Microstructure edge from overnight gaps and VWAP drift
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Volatility Dampener: Parkinson range (60d) to filter high-volatility junk
    # Replaces noisy 2-bar liquidity gate to improve signal stability
    parkinson = (np.log(high / (low + 1e-9))**2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 4. Synthesis: Balanced weighting of momentum and microstructure
    # Applying non-linear damping to reduce tail-risk and drawdown
    raw_signal = (0.4 * ZSCORE(trend) + 0.6 * ZSCORE(intraday_pressure)) * vol_dampener

    # 5. Smoothing: EMA(20) to balance signal responsiveness with turnover regularizer
    # 20-day window reduces signal churn relative to 12-day
    return RANK(EMA(raw_signal, 20))