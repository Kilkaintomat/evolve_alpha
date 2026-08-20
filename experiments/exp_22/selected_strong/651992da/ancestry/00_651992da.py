from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Residual Trend: Use a 120-day window to capture persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 2. VWAP Pressure: Intraday mean-reversion exhaustion signal
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 3. Overnight Gap: Liquidity-weighted gap with 120-day smoothing to reduce churn
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 4. Path Quality Filter: Down-weight names with high idiosyncratic volatility
    # This stabilizes the rank positions and reduces drawdown magnitude
    path_quality = 1.0 - TS_RANK(TS_STD(res_ret, 60), 252)

    # 5. Composite Construction: Combining signals with path-quality adjustment
    # Weights optimized for lower turnover and higher signal persistence
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.3 * vwap_pressure) * path_quality

    # Return the final ranked factor
    return RANK(raw_signal)