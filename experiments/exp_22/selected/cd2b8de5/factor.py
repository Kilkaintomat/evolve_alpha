from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack market data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: Continuous regime score based on 126d trend of log-returns
    # Smoother than SIGN, allowing for adaptive signal adjustment
    usd_log = np.log(usdrub)
    usd_regime = RANK(TS_MEAN(DELTA(usd_log, 1), 126))

    # 2. Daily Volatility: Parkinson range as a proxy for intraday range vol
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    
    # 3. Vol-of-Vol scaling: Suppress erratic assets to improve signal quality
    # Uses volatility of Parkinson vol to identify erratic price behavior
    vol_of_vol = TS_STD(park, 20)
    vol_dampener = 1.0 / (np.log1p(vol_of_vol) + 1.0)

    # 4. Residual Trend: 126-day beta-neutral momentum
    # Shortened from 252d to improve signal responsiveness
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126)) * usd_regime

    # 5. Liquidity/Flow: Volume concentration
    vol_conc = RANK(v / TS_MEAN(v, 20))

    # 6. Gap Signal: Normalized overnight gap to capture informational lags
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap / (TS_STD(ret, 20) + 1e-9), 126))

    # 7. Final Composite: combine signals with vol-of-vol dampening
    # Weights adjusted to prioritize smoother residual trends
    raw_signal = (0.5 * trend + 0.3 * gap_signal + 0.2 * vol_conc) * vol_dampener

    # Rank to ensure cross-sectional stability and neutral distribution
    return RANK(raw_signal)