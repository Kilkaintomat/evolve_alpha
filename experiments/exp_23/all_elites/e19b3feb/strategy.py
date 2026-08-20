from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for daily operations
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic residual momentum (30-day window)
    # Beta estimated on 252-day window to remain robust to regime changes
    beta = REGBETA(ret, mkt, 252).shift(1)
    resid_ret = ret - beta * mkt
    momentum = resid_ret.rolling(30).mean()
    
    # 2. Path quality metric: R-squared of price on time ramp
    # Penalizes non-linear, unstable streaks in momentum
    path_quality = RSQUARE_T(c, 30)
    
    # 3. Microstructure-aware liquidity filter
    # Abnormal volume relative to 60-day habit as a multiplier to momentum
    v_ma = v.rolling(60).mean()
    vol_shock = v / (v_ma + 1e-9)
    
    # 4. Integrate components: Momentum * Path Quality * Volatility Interaction
    # Path quality ensures we pick 'sustainable' moves, vol_shock filters exhaustion
    combined_signal = momentum * path_quality * vol_shock
    
    # 5. Long-window EMA (120-day) for path smoothing
    # Drastically reduces signal turnover to meet <10x target constraints
    smoothed_signal = EMA(combined_signal, 120)
    
    # Return the cross-sectional rank for stable long-only book allocation
    return RANK(smoothed_signal)