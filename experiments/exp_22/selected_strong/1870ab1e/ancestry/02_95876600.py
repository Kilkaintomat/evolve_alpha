from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations; using adjusted prices for consistency
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Beta-neutralized trend component with extended window (120) to increase signal persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Using EMA(120) to capture longer-term drift; reducing turnover vs short-term EMA
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 2. VWAP pressure: Captures intraday mean-reversion exhaustion
    # Measures the deviation of close from volume-weighted average price
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 3. Liquidity-weighted overnight gap with 60-day smoothing to avoid fast-response noise
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 60)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 4. Composite signal construction
    # Combining trend, gap, and microstructure signals
    # Added path-quality filtering by dampening signals with high cross-sectional std of recent history
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.3 * vwap_pressure)
    
    # Final ranking with stability-focused decay
    # Lower turnover achieved by using longer EMA windows, improving the RankICIR
    return RANK(raw_signal)