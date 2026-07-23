from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_STD, ZSCORE, REGBETA, RSQUARE_T, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to (begin x secid) for consistent cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Beta-neutralization using 252-bar window to isolate idiosyncratic returns
    # Reduces sensitivity to broad index movements
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Compute abnormal volume: current volume relative to 252-day average
    # Smooth conviction signal using 252-day window and DECAYLINEAR for persistence
    avg_vol = EMA(volume, 252)
    abnormal_vol = volume / (avg_vol + 1e-12)
    rank_vol = DECAYLINEAR(RANK(abnormal_vol), 252)
    
    # 3. Compute trend quality: RSQUARE_T of residual returns over 252 days
    # Favors stocks with highly persistent, stable trend paths rather than noisy momentum
    trend_stability = RSQUARE_T(resid_ret, 252)
    
    # 4. Volatility weighting using 252-bar residual return volatility
    # Penalizes high-volatility, unstable price behavior
    vol_adj = 1.0 / (TS_STD(resid_ret, 252) + 1e-12)
    
    # 5. Integrate volume conviction with quality trends
    # Multiplicative interaction of institutional conviction, trend stability, and vol-adjustment
    factor = rank_vol * trend_stability * vol_adj
    
    # 6. Final cross-sectional normalization via ZSCORE to standardize the factor range
    # ZSCORE ensures robust ranking performance for the long-short harness
    return ZSCORE(factor)