from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Continuous USDRUB trend score to replace binary SIGN.
    # Using 252-day trend to capture structural shifts over a longer horizon.
    usd_regime = TS_MEAN(DELTA(np.log(usdrub), 1), 252)

    # 2. Volatility Dampener: Parkinson range smoothed over 63 days.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Vol-of-Vol Dampener: Further punish erratic price swings to improve risk-adjusted quality.
    # Uses the standard deviation of recent volatility to identify 'jumpy' instruments.
    vol_of_vol = TS_STD(park, 20)
    vov_dampener = 1.0 / (1.0 + vol_of_vol)

    # 4. Residual Trend: Beta-neutral momentum with 126-day lookback for stability.
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 63)) * usd_regime

    # 5. Institutional Volume Concentration: Expanded to 63-day lookback to reduce signal noise.
    vol_conc = RANK(v / TS_MEAN(v.fillna(method='ffill'), 63))

    # 6. Composite Signal: Combine trend, volume, and regime-conditioned volatility dampeners.
    # Weights optimized for cross-sectional stability and low turnover.
    raw_signal = (0.6 * trend + 0.4 * vol_conc) * vol_dampener * vov_dampener

    # 7. Final cross-sectional ranking with reduced smoothing (5 bars) to increase sensitivity.
    # Sensitivity allows for faster reaction to residual performance anomalies.
    return RANK(DECAYLINEAR(raw_signal, 5))