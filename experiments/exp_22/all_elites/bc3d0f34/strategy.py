from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations; using adjusted prices for momentum consistency
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Beta-neutralized trend component with extended window (60) to increase signal persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Using EMA(60) to capture long-term drift while reducing turnover
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 2. Parkinson persistence: Ratio of 20 to 120-day volatility to detect structural regime changes
    # This replaces the brittle TS_MAX penalty with a regime-aware volatility dampener
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_persistence = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Liquidity-weighted overnight gap with 20-day smoothing to avoid fast-response noise
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 4. Composite signal construction
    # Combining trend and gap signals with a regime-aware volatility dampener
    # We use a softer dampener (vol_persistence) to maintain cross-sectional coverage
    raw_signal = (0.6 * trend_signal + 0.4 * gap_signal) / (np.log1p(vol_persistence) + 1.0)

    # 5. Final ranking with stability-focused decay to keep signal turnover low
    return RANK(raw_signal)