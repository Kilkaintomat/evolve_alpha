from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, SIGNEDPOWER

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
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
    # Using shorter windows for faster responsiveness to market shocks
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 60) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Residual Trend Component: Beta-neutralized, volatility-adjusted momentum
    # Scaling by TS_STD reduces weight on high-volatility, lower-conviction regimes
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_strength = EMA(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)
    trend_signal = RANK(trend_strength)

    # 4. Exhaustion component: Distance to yearly high
    dist_to_high = RANK(c / TS_MAX(c, 252))

    # 5. Overnight component: Gap signal with relative volume filter
    # Expanded EMA window from 20 to 60 to reduce excessive churn
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 60)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))

    # 6. Macro component: USDRUB trend to add non-equity-alpha
    macro_signal = RANK((usdrub / usdrub.shift(60)) - 1.0)

    # 7. Style Diversification: Dividend yield component
    yield_signal = RANK(div_yield)

    # 8. Composite construction: Ensemble of structural indicators
    # Equal-weighted approach to maintain diversity across micro and macro dimensions
    raw_signal = (0.25 * trend_signal + 0.15 * gap_signal - 0.15 * cs_spread - 0.1 * dist_to_high + 0.15 * yield_signal + 0.2 * macro_signal) * vol_dampener

    # Final ranking for stable cross-sectional cross-validation
    return RANK(raw_signal)