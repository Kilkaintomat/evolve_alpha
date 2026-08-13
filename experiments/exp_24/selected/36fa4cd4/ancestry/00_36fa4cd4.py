from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure Signal: Price-VWAP divergence (pressure)
    # Normalizing by log(close) to stabilize impact of large nominal prices
    pressure = (c - vw) / (c + 1e-9)

    # 2. Idiosyncratic Alpha: Market-neutral returns using 60-day window
    # Strips systemic market risk to focus on idiosyncratic return anomalies
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 3. Volatility Filter: Parkinson range volatility (20-day)
    # Normalize signals by intraday price friction to focus on relative movement
    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 4. Long-term trend filter (252 days) to avoid 'falling knives'
    # Dampens reversal signals when the security is in a persistent downtrend
    long_trend = (c / c.shift(252)).clip(0.8, 1.2)

    # 5. Combine signals: Use ZSCORE to equalize contribution and apply volatility scaling
    # Incorporate relative volume as a weight to bias towards liquid setups
    raw_signal = (ZSCORE(pressure) + ZSCORE(res_ret)) * long_trend
    
    # Normalize by range volatility to prioritize consistent price action
    scaled_signal = raw_signal / (range_vol + 1e-6)

    # 6. Smoothing: 60-day EMA to balance signal reactivity and turnover
    # Increased window to 60 to align with turnover targets and reduce autocorrelation
    smoothed = EMA(scaled_signal, 60)

    # Final cross-sectional rank for long-only book construction
    return RANK(smoothed)