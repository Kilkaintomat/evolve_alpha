from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_STD, SIGNEDPOWER, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Parkinson Volatility to capture intraday noise
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_norm = TS_STD(parkinson, 20)

    # 2. Non-linear Price Pressure
    # SIGNEDPOWER dampens outliers for improved cross-sectional stability
    vwap_pressure = SIGNEDPOWER(close / vwap - 1, 0.5)

    # 3. Lead-lag beta-sensitivity: captures beta-residual performance shifts
    # Sensitive to the market's recent directional impact on the individual stock
    beta_lead_lag = CORR(ret, mkt_ret.shift(1), 20)

    # 4. Composite signal combining microstructure and beta-dynamics
    # Multiplicative interaction prioritizes stocks with both high microstructure stress
    # and significant sensitivity to recent market moves
    raw_signal = (vwap_pressure * vol_norm * beta_lead_lag)
    
    # 5. Smoothing for turnover control and T+1 execution stability
    # 20-bar window provides better responsiveness than 60-bar while adhering to constraints
    smoothed = EMA(raw_signal, 20)

    # Final ranking for beta-neutral projection
    return ZSCORE(RANK(smoothed))