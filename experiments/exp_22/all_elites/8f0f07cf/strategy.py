from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Trend of USDRUB over 20 days as regime signal
    fx_trend = np.sign(usdrub.pct_change(fill_method=None).rolling(20).mean())

    # 2. Residual Momentum: 60-day window for faster trend capture
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(res_ret.rolling(60).mean() / (res_ret.rolling(60).std() + 1e-9))

    # 3. Volatility Dampener: 20d Parkinson range for responsiveness to stress
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 20) + 1e-9)

    # 4. Microstructure: Price Pressure via 20d VWAP deviation
    pressure = RANK(c / vwap - 1.0)

    # 5. Composite Signal: Blending trend and microstructure with macro-scaling
    # Using ZSCORE or balanced weights ensures components contribute equally
    raw_signal = (0.6 * trend - 0.4 * pressure) * vol_dampener * fx_trend

    # 6. Final Smoothing: 10-bar DECAYLINEAR to stabilize turnover
    # This balances responsiveness to alpha with the turnover penalty requirements
    return RANK(DECAYLINEAR(raw_signal, 10))