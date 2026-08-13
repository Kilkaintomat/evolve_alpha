from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime weight.
    # Using 252d to capture longer-term FX trends, reducing sensitivity to daily noise.
    log_usd = np.log(usdrub)
    usd_delta = DELTA(log_usd, 252)
    usd_regime = EMA(usd_delta, 126)

    # 2. Volatility Dampener: Parkinson range smoothed over 252 days for stability.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 252)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 252-day lookback.
    # Expanded lookback reduces turnover and aligns with macro cycles.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = (EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * SIGN(usd_regime)

    # 4. Abnormal Amihud Liquidity Shock (60d lookback for reliability).
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    amihud_norm = (amihud / TS_MEAN(amihud, 60)) - 1.0
    liq_shock = amihud_norm

    # 5. Volatility-Adjusted Gap Component with Volume weighting.
    # Weighting by relative turnover captures institutional liquidity shocks.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = (gap / (TS_STD(ret, 20) + 1e-9)) * (v / TS_MEAN(v, 20).replace(0, 1))

    # 6. Composite Signal Construction: Weighted for long-term stability.
    raw_signal = (
        0.5 * trend + 
        0.3 * gap_signal - 
        0.2 * liq_shock
    ) * vol_dampener

    # 7. Smoothing: WMA_CN to dampen high-frequency churn further.
    smoothed_signal = WMA_CN(raw_signal, 20)

    # Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(smoothed_signal)