from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, LOG, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Use Parkinson range as a robust volatility proxy to capture microstructure frictions
    # Parkinson range uses high/low extremes to estimate volatility, less sensitive to daily noise
    parkinson_vol = (LOG(h) - LOG(lo))**2
    
    # Normalize by log-scaled turnover volume to prevent liquidity outliers from dominating
    # LOG-scaling prevents volume spikes from skewing the cross-sectional ranking
    vol_weight = LOG(v + 1e-6)
    signal = parkinson_vol / (vol_weight + 1e-9)
    
    # Apply volatility-scaling to gate the signal in high-risk regimes
    # Scaling by 20-day return volatility suppresses entries during volatile drawdowns
    vol_scale = TS_STD(ret, 20)
    scaled_signal = signal / (vol_scale + 1e-8)
    
    # Apply decay to capture persistent behavioral biases
    # 45-day window balances the signal decay with turnover costs, aiming for lower churn
    smoothed = DECAYLINEAR(scaled_signal, 45)
    
    # Residualize against market returns to isolate idiosyncratic alpha
    # Beta estimated on a 60-day window to capture time-varying sensitivities
    beta = REGBETA(ret, mkt_ret, 60)
    beta_neutral = smoothed - (beta.shift(1) * mkt_ret)
    
    # Return normalized rank-based signal to ensure cross-sectional stability
    # RANK is outlier-resistant and stabilizes the book holdings compared to ZSCORE
    return RANK(beta_neutral)