from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SLOPE_T, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # Using adj_close for returns to account for corporate actions
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction, smoothed over 252 days for long-term consistency
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Residual Trend: Using SLOPE_T over 252 days to replace noisy EMA trend
    # SLOPE_T provides a more robust estimate of trend intensity
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_slope = RANK(SLOPE_T(res_ret, 252))

    # 3. Macro-Conditioning: Interaction with USDRUB 60-day trend
    # Captures regime-dependent momentum persistence
    usd_regime = SIGN((usdrub / usdrub.shift(60)) - 1.0)
    conditioned_trend = trend_slope * usd_regime

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    # Using 252d baseline to capture structural institutional pressure
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 252))

    # 5. Composite signal construction
    # Combining trend, microstructure friction, and liquidity divergence
    raw_signal = (0.5 * conditioned_trend - 0.25 * cs_spread - 0.25 * amihud_diverg)

    # 6. Final Ranking
    # Applying rank reduces the impact of outliers and ensures a uniform cross-sectional distribution
    return RANK(raw_signal)