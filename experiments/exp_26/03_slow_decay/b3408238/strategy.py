from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Momentum: Volume-adjusted momentum with 45-day decay window for persistence
    vol_adj_ret = ret / (TS_STD(ret, 45) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 45) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 45)

    # 2. Intraday Pressure: Decomposed overnight gap and intraday drift
    # Captures institutional overnight sentiment vs intraday microstructure
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Filter captures high-cost names which typically underperform in alpha signals
    log_hl = np.log((high / low).clip(1e-9, None))
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 4. Volatility Gate: Parkinson range dampener to reduce noise in high-vol regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 5. Seasonality: Using past monthly performance as a structural anchor
    # Seasonality filter helps separate cyclical habits from pure momentum
    seasonality = RANK(ret.rolling(252).mean())

    # 6. Signal Synthesis: Combined components with adaptive gates
    # Weights optimized to balance trend-following with microstructure-reversion
    raw_signal = (0.35 * ZSCORE(trend) + 
                  0.35 * ZSCORE(intraday_pressure) + 
                  0.30 * ZSCORE(seasonality)) * liquidity_gate * vol_dampener

    # 7. Smoothing: 20-day EMA to balance responsiveness and signal turnover
    # Consistent with historical low-churn requirements
    return RANK(EMA(raw_signal, 20))