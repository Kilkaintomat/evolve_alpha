from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, TS_MEAN, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide format for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Extended window (90) to improve signal persistence and reduce turnover (autocorr stabilization)
    window = 90
    
    # Use rank-based relative volume to mitigate impact of extreme volume surges
    # This replaces the noisy linear ratio to improve RankIC stability
    v_mean = TS_MEAN(v, window)
    rel_vol = RANK((v - v_mean) / (v_mean + 1e-12))
    
    # Calculate idiosyncratic return using a responsive 20-bar beta window
    # Shortening the window improves reaction to time-varying market risk
    beta = REGBETA(ret, mkt, 20)
    resid_ret = ret - beta.shift(1) * mkt
    
    # Volatility normalization: adjust by inverse 30-bar return std
    # This prevents high-noise/high-volatility periods from distorting the signal
    vol_scaler = 1.0 / (TS_STD(ret, 30) + 1e-12)
    
    # Combined signal structure: idiosyncratic alpha scaled by volatility and volume intensity
    # EMA smoothing (span 5) reduces high-frequency noise and churn
    combined = EMA(resid_ret * vol_scaler + rel_vol, 5)
    
    # Final cross-sectional ZSCORE/RANK for robust portfolio selection
    return RANK(ZSCORE(combined))