from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioned Residual Momentum
    # 252d beta for structural stability; use EMA-based USDRUB trend for smoother regime signaling
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    # Use EMA(diff) normalized by std as a continuous trend indicator instead of binary sign
    usd_delta = (usdrub / usdrub.shift(60)) - 1.0
    usd_smoothed_trend = EMA(usd_delta, 60)
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * usd_smoothed_trend

    # 2. Parkinson Volatility Normalization (aligned to 252d to match momentum window)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_z = ZSCORE(EMA(park, 252))

    # 3. Amihud Divergence Baseline (252d window for institutional pressure)
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 252))

    # 4. Composite Signal Construction
    # Prioritize trend persistence and liquidity costs scaled by long-term volatility
    raw_signal = (0.7 * trend - 0.3 * amihud_diverg) / (1.0 + 0.2 * vol_z)

    # 5. Final cross-sectional ranking
    # Provide robust daily ordering
    return RANK(raw_signal)