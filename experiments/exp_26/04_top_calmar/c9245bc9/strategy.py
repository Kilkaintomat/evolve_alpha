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
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Momentum: 45-day decay window for regime-sensitive trend capture
    vol_adj_ret = ret / (TS_STD(ret, 45) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 45) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 45)

    # 2. Intraday Pressure: Overnight gap captures overnight sentiment
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Microstructure: Corwin-Schultz spread proxy to measure liquidity friction
    log_hl = np.log((high / low).clip(1e-9, None))
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 4. Seasonality: Dividend yield proxy for upcoming ex-dividend price anticipation
    div_seasonality = RANK(div_yield)

    # 5. Volatility Gate: Parkinson dampener refined for path quality
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 6. Signal Synthesis: Combine momentum, pressure, and dividend seasonality
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(intraday_pressure) + 0.3 * div_seasonality) * liquidity_gate * vol_dampener

    # 7. Smoothing: EMA(20) to filter high-churn signals and improve persistence
    return RANK(EMA(raw_signal, 20))