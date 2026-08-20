from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Continuous regime mapping via tanh of USDRUB trend
    # Provides smooth transition compared to binary thresholds
    usd_delta = DELTA(np.log(usdrub), 20)
    usd_regime = np.tanh(EMA(usd_delta, 60) * 10.0)

    # 2. Risk Control: 20-day Parkinson range to improve risk-adjustment responsiveness
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum refined for recent persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret / (TS_STD(res_ret, 60) + 1e-9), 20)) * usd_regime

    # 4. Tactical Reversal: VWAP-deviation captures intraday price pressure/crowding
    vwap_dev = RANK(-(c / vwap.replace(0, 1e-9) - 1.0))

    # 5. Composite Signal: Balancing momentum trend and tactical reversal
    # weights prioritize trend but hedge with tactical mean-reversion
    raw_signal = (0.7 * trend + 0.3 * vwap_dev) * vol_dampener

    # 6. Final Signal Construction: Accelerated decay for regime sensitivity
    # Window set to 15 to balance turnover costs and information recency
    return RANK(DECAYLINEAR(raw_signal, 15))