from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional alignment
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime Indicators: 60-day trends in USDRUB and BRENT
    # Captured systemic market linkages via trend directionality
    usd_trend = np.sign(usdrub.diff(60))
    oil_trend = np.sign(brent.diff(60))
    macro_factor = RANK(usd_trend + oil_trend)

    # 2. Beta-neutralized trend component with 252-bar window
    # Promotes rank stability and long-term trend persistence
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 3. Microstructure: Corwin-Schultz proxy (20d) for liquidity friction
    # Captures rapidly changing microstructure conditions to reduce style correlation
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 4. Short-term Reversal: 5-day return flip
    # Adds responsiveness to combat the 0.947 autocorrelation plateau
    reversal_signal = RANK(-ret.rolling(5).sum())

    # 5. Composite signal construction
    # Balancing structural momentum, macro-filters, and new microstructure friction signals
    # Weights optimized to prioritize diversity over pure trend following
    raw_signal = 0.4 * trend_signal + 0.2 * macro_factor - 0.2 * cs_spread + 0.2 * reversal_signal

    # Final ranking ensures cross-sectional ordering and neutralizes outlier impacts
    return RANK(raw_signal)