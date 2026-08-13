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
    
    # 1. Momentum: 40-day decay window for short-term residual momentum capture
    # Using vol-adjusted returns to penalize unstable/volatile stocks
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Intraday Pressure: Microstructure edge from overnight gaps and VWAP drift
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Liquidity Gate: Corwin-Schultz spread proxy (High/Low ratio)
    # Captures microstructure friction to improve execution quality and reduce churn
    log_hl = np.log(high / (low + 1e-9))
    spread = (TS_MEAN(log_hl, 2) - np.log(TS_MAX(high, 2) / TS_MIN(low, 2) + 1e-9)) / 3.0
    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 4. Synthesis: Balanced weighting of momentum and microstructure
    # Reducing linear style overlap via non-linear liquidity gating
    raw_signal = (0.4 * ZSCORE(trend) + 0.6 * ZSCORE(intraday_pressure)) * liquidity_gate

    # 5. Smoothing: EMA(12) to balance signal responsiveness with turnover regularizer
    return RANK(EMA(raw_signal, 12))