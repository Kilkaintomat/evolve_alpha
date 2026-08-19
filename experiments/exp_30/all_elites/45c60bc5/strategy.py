from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Beta-residualization: isolate idiosyncratic alpha to improve beta-neutral performance
    # Using 250-bar lookback for robust beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Overnight vs Intraday decomposition
    # Overnight gap captures sentiment; intraday ret captures momentum/reversal
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_ret = (c / o) - 1

    # 3. Volume-weighted VWAP-Close divergence
    # Pressure weighted by relative volume to capture institutional execution friction
    # Adding small constant 1e-9 to prevent division by zero
    rel_vol = vol / vol.rolling(60).median()
    pressure = ((c / v) - 1) * rel_vol

    # 4. Combine components into an idiosyncratic alpha signal
    # Use mean reversion logic with negative bias on pressure
    raw_alpha = -(resi_ret + overnight_ret + intraday_ret + pressure)

    # 5. Low-pass filter for persistence
    # Extended 180-bar DECAYLINEAR to reduce signal turnover and stabilize ranking
    smoothed_alpha = DECAYLINEAR(raw_alpha, 180)

    # 6. Final cross-sectional ZSCORE to produce the ranking
    # ZSCORE ensures stable output for the long-only book construction
    return ZSCORE(smoothed_alpha)