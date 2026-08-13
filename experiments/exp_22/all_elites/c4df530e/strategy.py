from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, ZSCORE, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking panel data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Residual trend: 120d decay window for structural persistence
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120)

    # 2. Macro Tilt: Condition trend by recent USDRUB trend to improve regime stability
    usd_delta = (usd / usd.shift(20)) - 1.0
    macro_tilt = np.sign(usd_delta)
    trend_macro = trend * macro_tilt

    # 3. Microstructure: Smoothed intraday reversal (30d EMA) to reduce turnover
    intraday_rev = -RANK(EMA((c / o) - 1.0, 30))

    # 4. Relative Volume: Capture abnormal volume shocks (current/mean - 1)
    rel_vol = RANK((v / TS_MEAN(v, 60).replace(0, 1e-9)) - 1.0)

    # 5. Parkinson Volatility Filter: Dampen signals in high-range volatility regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 - RANK(EMA(park, 60))

    # 6. Composite Construction: Aggregate drivers with rank-persistence constraint
    # Weights balanced to manage turnover (lower churn via 30d reversal) and add macro sensitivity
    raw_signal = (0.4 * RANK(trend_macro) + 0.3 * intraday_rev + 0.3 * rel_vol) * vol_dampener

    # 7. Final Ranking with TS_RANK applied to improve cross-sectional stability over time
    return RANK(TS_RANK(raw_signal, 20))