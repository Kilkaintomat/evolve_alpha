from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Momentum Component: 40-day decay window with volume-adj return for stability
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Mean-Reversion Component: 5-day reversal for short-term alpha
    reversal = -RANK(ret.rolling(5).sum())

    # 3. Microstructure Pressure: Decomposed overnight (gap) and intraday (vwap) divergence
    # Use turnover-based Amihud for reliable liquidity filtering
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(60).mean()
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_divergence = (close / (vwap + 1e-9)) - 1.0
    pressure = -(overnight_gap + 0.5 * intraday_divergence) / (1.0 + RANK(amihud))

    # 4. Adaptive Volatility Gate: Regime-switching filter using range volatility
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(60).std()))

    # 5. Signal Synthesis: Weighted components
    # Balanced weights to emphasize microstructure and momentum
    raw_signal = (0.35 * ZSCORE(trend) + 0.25 * ZSCORE(reversal) + 0.4 * ZSCORE(pressure)) * vol_gate

    # 6. Smoothing: 20-day EMA to balance responsiveness and churn
    return RANK(EMA(raw_signal, 20))