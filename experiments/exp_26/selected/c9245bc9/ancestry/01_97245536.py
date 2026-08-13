from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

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
    turnover = panel['turnover'].unstack('secid')

    # 1. Faster Trend Momentum: 40-day decay window for improved sensitivity to recent regime residuals
    vol_adj_ret = ret / (TS_STD(ret, 40) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 40) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Intraday Pressure: Capturing overnight sentiment and intraday drift
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Microstructure Friction: Corwin-Schultz spread estimator (simplified proxy)
    # Captures liquidity-related microstructure risk not captured by volume alone
    spread_prox = (np.log(high) - np.log(low)).pow(2)
    cs_spread = spread_prox / (TS_MEAN(spread_prox, 20) + 1e-9)

    # 4. Dynamic Volatility Gate: Parkinson dampener refined for path quality
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + ZSCORE(parkinson).clip(0, None))

    # 5. Signal Synthesis: Balanced weighting targeting recency and path robustness
    # Subtracting CS spread and volatility to penalize low-quality, high-cost names
    raw_signal = (0.4 * ZSCORE(trend) + 0.4 * ZSCORE(intraday_pressure) - 0.2 * RANK(cs_spread)) * vol_dampener

    # 6. Adaptive Smoothing: Volatility-scaled signal filter to reduce turnover and sharpen signalpersistence
    # Using a 20-day EMA to replace the 12-day; more robust to noise at the cost of slight lag
    return RANK(EMA(raw_signal, 20))