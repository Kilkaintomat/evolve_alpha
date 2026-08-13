from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Momentum: 40-day decay window for short-term residual momentum capture
    # Using vol-adjusted returns to penalize unstable/volatile stocks
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Intraday Pressure: Microstructure edge from overnight gaps and VWAP drift
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Liquidity Gate: Abnormal Corwin-Schultz spread proxy
    # Measures current spreads relative to 60-day mean to capture liquidity shocks
    log_hl = np.log((high / (low + 1e-9)).clip(1e-9, None))
    spread = (TS_MEAN(log_hl, 5) - np.log(TS_MAX(high, 5) / TS_MIN(low, 5) + 1e-9)) / 3.0
    abnormal_spread = spread / (TS_MEAN(spread, 60) + 1e-9)
    liquidity_gate = 1.0 / (1.0 + RANK(abnormal_spread.clip(0, None)))

    # 4. Volatility Dampener: Parkinson-range low-volatility bias
    # Parkinson-range volatility is smoothed and inverted for a low-volatility bias
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson.clip(0, None)))

    # 5. Synthesis: Balanced weighting of momentum and microstructure
    # Combining alpha sources with risk-filtering liquidity and volatility gates
    raw_signal = (0.4 * ZSCORE(trend) + 0.6 * ZSCORE(intraday_pressure)) * liquidity_gate * vol_gate

    # 6. Smoothing: EMA(90) significantly reduces turnover
    # Extended window to align with slow signal persistence and minimize regularizer drag
    return RANK(EMA(raw_signal, 90))