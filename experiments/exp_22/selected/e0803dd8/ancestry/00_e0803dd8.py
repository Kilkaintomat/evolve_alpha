from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum Trend: 126-day beta-neutralized trend
    # Extended window to 126 days to reduce noise and improve rank stability
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 2. Microstructure: Corwin-Schultz proxy for liquidity friction
    # 120-day EMA to smooth microstructure noise and reduce rank turnover
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 3. Institutional Pressure: VWAP Deviation
    # Captures significant institutional price impact
    vwap_dev = RANK(c / vwap.replace(0, np.nan) - 1.0)

    # 4. Liquidity-Divergence: Amihud-based tail-risk component
    # Uses 252-day lookback to account for longer-term liquidity regimes
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 252), 0.5))

    # 5. Continuous Trend Strength: Replacing binary abs_mom filter
    # Uses 252-day EMA trend to modulate conviction without binary flips
    conviction = RANK(EMA(ret, 252))

    # 6. Composite Signal construction
    # Weighted for stability: trend dominates, microstructure filters liquidity friction
    raw_signal = (0.4 * trend + 0.2 * conviction - 0.2 * cs_spread - 0.2 * vwap_dev - 0.1 * amihud_diverg)

    # Return final ranking: ensures cross-sectional ordering and handles NaNs implicitly
    return RANK(raw_signal)