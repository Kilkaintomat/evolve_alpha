from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack raw data for signal generation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Beta-residualization: isolate stock-specific skill from market beta
    # Using 250-bar window as per standard beta estimation requirement
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta * mkt_ret

    # 2. Decompose performance into overnight gap and intraday drift
    # Overnight gap captures news diffusion; Intraday drift captures institutional execution
    gap = (o / c_prev) - 1.0
    drift = (c / o) - 1.0

    # 3. Calculate Liquidity/Volume pressure
    # Ratio of current volume to trailing median indicates institutional conviction
    vol_norm = v / v.rolling(60).median()

    # 4. Integrate components into a multi-factor signal
    # Combine drift, gap, and residualized returns weighted by liquidity pressure
    raw_signal = (RANK(drift) + RANK(gap)) * RANK(resid_ret) * RANK(vol_norm)

    # 5. Apply decay to manage turnover and filter high-frequency noise
    # 10-bar decay balances response time with signal stability
    final_factor = DECAYLINEAR(raw_signal, 10)

    # 6. Return final cross-sectional rank for consistent signal delivery
    return RANK(final_factor)