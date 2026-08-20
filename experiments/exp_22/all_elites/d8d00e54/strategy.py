from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using unstack for efficient vectorized alignment
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Liquidity Shock: Abnormal volume signal
    # Median 60d turnover as base helps normalize liquidity regime
    turnover = v.div(TS_MEAN(v, 60).replace(0, 1e-9))
    liq_shock = RANK(turnover)

    # 2. Residual Performance: Beta-neutral trend using 21-day window
    # Shortening window to 21d captures faster residual momentum
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = ZSCORE(DECAYLINEAR(res_ret / (TS_STD(res_ret, 21) + 1e-9), 21))

    # 3. Microstructure: VWAP-deviation to capture liquidity pressure
    # Tactical reversal component capturing intraday mean-reversion
    vwap_pressure = ZSCORE(c / vwap.replace(0, 1e-9) - 1.0)

    # 4. Composite: Non-linear interaction between trend and microstructure
    # Interaction term isolates alpha when trend and mean-reversion signals converge
    raw_signal = (trend * vwap_pressure) * liq_shock

    # 5. Final Ranking: 10-day decay for alpha recency
    # Balancing noise filtering with the need for immediate signal response
    return RANK(DECAYLINEAR(raw_signal, 10))