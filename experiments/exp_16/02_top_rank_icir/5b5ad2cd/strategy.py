from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, ZSCORE, SLOPE_T, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic return: 90-day window is robust for trend persistence
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Additive component 1: Momentum (Rank-normalized)
    # Normalizing via RANK prevents outliers from shifting the entire distribution
    mom = RANK(resid_ret)
    
    # 3. Additive component 2: Volume-based conviction
    # Uses 63-bar window for trend consistency as per recent evidence
    vol_ma = EMA(vol, 63)
    vol_conviction = RANK(vol / (vol_ma + 1e-12))
    
    # 4. Additive component 3: Quality filter (Trend Conviction)
    # SLOPE_T / TS_STD measures R^2-like stability of the price path
    trend_conv = RANK(SLOPE_T(resid_ret, 63) / (TS_STD(resid_ret, 63) + 1e-12))
    
    # 5. Additive component 4: Liquidity penalty (Amihud)
    # Penalize illiquid names that cause high book churn and transaction costs
    amihud = RANK(abs(ret) / (value + 1e-12))
    
    # 6. Final Signal: Additive blend of normalized features
    # This structure is significantly more stable than multiplicative ones
    raw_signal = mom + vol_conviction + trend_conv - amihud
    
    # 7. Smooth with 40-bar EMA for responsive yet stable ranking evolution
    # Shorter window than before to reduce lag in regimes while maintaining autocorrelation
    smoothed_signal = EMA(raw_signal, 40)
    
    # Final cross-sectional rank
    return RANK(smoothed_signal)