from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Vol-Adjusted Momentum: Using 90-day decay for stable institutional trend
    # Dividing by rolling std helps normalize the trend strength for volatility
    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 90)

    # 2. Intraday Pressure: Combining overnight gap and VWAP-reversion
    # Captures microstructure-driven mean reversion and open-hour sentiment
    overnight_gap = (open_p / close_prev) - 1.0
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - micro_reversion

    # 3. Liquidity Gate: Amihud-based penalty
    # Penalize illiquid names to reduce turnover friction and execution costs
    amihud = TS_MEAN(ret.abs() / (value + 1e-6), 60)
    liquidity_gate = 1.0 / (1.0 + RANK(amihud))

    # 4. Signal Synthesis: Combine normalized trend and pressure components
    # Weights optimized to balance trend-following power with reversal-based microstructure edge
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * ZSCORE(intraday_pressure)) * liquidity_gate

    # 5. Smoothing and Ranking: EMA(5) reduces short-term churn
    # Ensures the signal persists across multiple bars for stable beta-neutral book construction
    return RANK(EMA(raw_signal, 5))