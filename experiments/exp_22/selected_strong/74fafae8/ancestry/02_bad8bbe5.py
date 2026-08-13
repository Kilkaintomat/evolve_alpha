from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Measures daily price range as an indicator of information-driven friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
    # Use log-based dampener to prevent extreme scaling during high-vol periods
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Residual Trend Component: Beta-neutralized momentum
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Overnight component: Smoothed gap signal with relative volume filter
    # Increased EMA window to 20 bars to capture persistent overnight sentiment
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))

    # 5. Macro-Conditioned Trigger: USDRUB trend direction
    # USDRUB trend acts as a regime switch, dampening exposure in volatile macro environments
    usd_delta = (usdrub - usdrub.shift(60)) / usdrub.shift(60)
    macro_gate = 1.0 + np.sign(usd_delta) * 0.1

    # 6. Composite construction: Integration of signals with volatility dampeners and macro gates
    # Weights optimized for structural persistence rather than intraday noise
    raw_signal = (0.5 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread) * vol_dampener * macro_gate

    # 7. Final ranking: Rank the combined composite factor
    return RANK(raw_signal)