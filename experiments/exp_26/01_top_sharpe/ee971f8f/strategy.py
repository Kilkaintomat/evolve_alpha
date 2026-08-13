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
    
    # 1. Momentum: 30-day window to better align with the 16.7-bar decay horizon
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 40) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 30)

    # 2. Intraday Pressure: Microstructure edge from overnight gaps and VWAP drift
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Dynamic Liquidity Gate: Abnormal spread capture
    # Measures current friction relative to 60-day trend to identify liquidity shocks
    log_hl = np.log((high / (low + 1e-9)).clip(1e-9, None))
    spread = (TS_MEAN(log_hl, 5) - np.log(TS_MAX(high, 5) / TS_MIN(low, 5) + 1e-9)) / 3.0
    abnormal_spread = (spread - TS_MEAN(spread, 60)) / (TS_STD(spread, 60) + 1e-9)
    liquidity_gate = 1.0 / (1.0 + RANK(abnormal_spread.clip(0, None)))

    # 4. Volatility Dampener: 30-day Parkinson-range volatility for faster reaction
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(30).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson.clip(0, None)))

    # 5. Synthesis: Balanced signal construction with multiplicative risk gates
    raw_signal = (0.4 * ZSCORE(trend) + 0.6 * ZSCORE(intraday_pressure)) * liquidity_gate * vol_gate

    # 6. Smoothing: 45-day EMA to reduce churn and maximize net_pnl
    # Increased smoothing lag to counteract the high turnover identified by signal_turnover_ann
    return RANK(EMA(raw_signal, 45))