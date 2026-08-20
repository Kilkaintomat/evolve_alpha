from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual trend: 120d decay window for structural persistence
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120)

    # 2. Microstructure: Fast intraday reversal (10d EMA) to capture friction
    intraday_rev = -RANK(EMA((c / o) - 1.0, 10))

    # 3. Relative Volume: Capture liquidity shocks (abnormal volume)
    rel_vol = RANK(v / TS_MEAN(v, 60).replace(0, 1e-9))

    # 4. Parkinson Volatility Filter: Robust rank-based dampening of signal in high-vol regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 - RANK(EMA(park, 60))

    # 5. Composite Construction: Balance trend, mean-reversion, and liquidity/volatility drivers
    # Weights balanced to manage turnover and signal quality
    raw_signal = (0.4 * RANK(trend) + 0.3 * intraday_rev + 0.3 * rel_vol) * vol_dampener

    # Final ranking for uniform cross-sectional distribution
    return RANK(raw_signal)