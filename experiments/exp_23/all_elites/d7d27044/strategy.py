from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, EMA, RANK, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: VWAP Deviation as price pressure proxy
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Lead-Lag: Incorporate lagged market return to capture microstructure shifts
    market_lag = mkt.shift(1)
    signal = vwap_spread * market_lag

    # 3. Robust Volatility Scaling: Parkinson-range to penalize high-noise intraday regimes
    # 0.361 is the constant factor for Parkinson range estimation
    parkinson_var = (h / lo).apply(lambda x: 0.361 * (x**2)).rolling(20).mean()
    parkinson_vol = (parkinson_var + 1e-9)**0.5
    scaled_signal = signal / parkinson_vol

    # 4. Residualization: Remove beta to isolate idiosyncratic stock-specific alpha
    beta = REGBETA(ret, mkt, 252)
    resid_signal = scaled_signal - beta.shift(1) * mkt

    # 5. Smoothing: 60-bar EMA to control turnover regularizer and suppress noise
    smoothed = EMA(resid_signal, 60)

    # 6. Neutralization: Enforce cross-sectional neutrality for stable book participation
    return ZSCORE(smoothed)