from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for vectorized operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual trend estimation
    # Beta-neutralizing return over a 252-day window
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120)

    # 2. Microstructure: Intraday reversal scaled by 40d EMA to reduce noise
    # Slower decay (40d) compared to 10d to lower signal turnover
    intraday_rev = -RANK(EMA((c / o) - 1.0, 40))

    # 3. Liquidity Shock: Abnormal volume metric
    # Captures inflection points in institutional participation
    avg_v = TS_MEAN(v, 60).replace(0, 1e-9)
    rel_vol = RANK(v / avg_v - 1.0)

    # 4. Parkinson Volatility Filter
    # Dampens signals during high-volatility regimes to protect the book
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 - RANK(EMA(park, 60))

    # 5. Composite Construction
    # Combining components with weights; 0.4 trend, 0.3 reversal, 0.3 volume
    raw_signal = (0.4 * RANK(trend) + 0.3 * intraday_rev + 0.3 * rel_vol) * vol_dampener

    # 6. Cross-sectional Residualization
    # Forces the signal to be neutral relative to the cross-sectional mean
    # This addresses the negative beta-neutral book performance
    final_signal = ZSCORE(raw_signal - TS_MEAN(raw_signal, 60))

    # Final ranking for stable long-only book construction
    return RANK(final_signal)