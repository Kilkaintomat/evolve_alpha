from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioned Residual Momentum
    # Use a 252d beta for structural stability and condition on the USDRUB 60d trend
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    usd_trend = np.sign(usdrub.diff(60))
    # Momentum factor penalized by sign of macro trend to capture regime persistence
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * usd_trend

    # 2. Parkinson Volatility Normalization
    # Use ZSCORE to normalize the Parkinson range, dampening structural noise
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_z = ZSCORE(EMA(park, 60))

    # 3. Amihud Divergence Baseline
    # Use 252d lookback to isolate institutional liquidity pressure
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 252))

    # 4. Composite Signal Construction
    # Prioritize stable trend persistence and liquidity costs
    # Dampen the signal using the normalized Parkinson volatility Z-score
    raw_signal = (0.7 * trend - 0.3 * amihud_diverg) / (1.0 + 0.2 * vol_z)

    # 5. Final cross-sectional ranking
    # Uniform distribution ensures robustness against outliers and style crowding
    return RANK(raw_signal)