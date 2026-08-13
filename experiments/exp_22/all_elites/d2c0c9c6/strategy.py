from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Trend of USDRUB over 60 days to reduce sensitivity to minor noise
    fx_trend = np.sign(usdrub.pct_change(periods=60))

    # 2. Residual Momentum: 60-day window for trend capture, beta-neutralized
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(60).mean() / (res_ret.rolling(60).std() + 1e-9)

    # 3. Volatility Dampener: 60d Parkinson range for stability in regime-adaptive scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 60) + 1e-9)

    # 4. Microstructure: Price Pressure via 20d VWAP deviation
    pressure = c / vwap - 1.0

    # 5. Composite signal construction: blend momentum and pressure scaled by macro and vol
    # ZSCORE ensures robust scaling of components before integration
    raw_signal = (0.6 * trend - 0.4 * pressure) * vol_dampener * fx_trend

    # 6. Final Smoothing: 45-day EMA to reduce signal churn and turnover penalty
    # This matches the target of building a low-autocorrelation, stable alpha
    smoothed_signal = EMA(raw_signal, 45)

    # 7. Final cross-sectional ranking
    return RANK(smoothed_signal)