from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: use adj_close for momentum and volume for flow analysis
    # Unstack to wide format (begin x secid) for vectorization
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Beta-Neutral Residualization: Extract alpha not correlated to market
    # Use a 60-day window for robust beta estimation
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta * mkt
    
    # 2. Price-Volume Interaction: Use 60-day correlation to gauge conviction
    # This mechanism identifies when price movements are supported by trading volume
    pv_corr = TS_CORR(res_ret, v, 60)
    
    # 3. Volatility Scaling: Standardize the signal to mitigate outliers
    # Use 20-day trailing STDs to dampen high-volatility, lower-conviction periods
    vol = TS_STD(res_ret, 20)
    scaled_factor = pv_corr / (vol + 1e-9)
    
    # 4. Persistence Smoothing: Enforce continuity in ranking
    # Use a 40-day EMA to significantly reduce rank churn (increasing autocorrelation)
    # This directly optimizes for the turnover penalty
    smoothed_factor = EMA(scaled_factor, 40)
    
    # 5. Cross-sectional Ranking: Standardize output for long-only/long-short harness
    # ZSCORE ensures stable cross-sectional distribution every bar
    return ZSCORE(smoothed_factor)