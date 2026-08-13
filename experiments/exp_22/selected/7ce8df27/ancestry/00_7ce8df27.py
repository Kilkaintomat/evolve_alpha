from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Trend: Beta-neutral momentum using 252-day window
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 2. Macro-Conditioned Tilt: USDRUB trend as a regime-aware filter
    macro_bias = np.sign(usdrub / usdrub.shift(60) - 1.0)
    trend_macro = RANK(trend * macro_bias)

    # 3. Overnight Drift: Smoothed 60d gap to capture systematic sentiment
    # Extended window reduces turnover compared to 20d
    overnight = (o / c.shift(1)) - 1.0
    overnight_drift = RANK(EMA(overnight, 60))

    # 4. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Lower sensitivity to volume spikes compared to Amihud
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 5. Composite signal construction
    # Balancing trend, drift, and microstructure for lower turnover
    raw_signal = (0.5 * trend_macro + 0.3 * overnight_drift - 0.2 * cs_spread)

    # 6. Volatility normalization using ZSCORE
    vol_norm = ZSCORE(raw_signal)

    # 7. Final cross-sectional ranking
    return RANK(vol_norm)