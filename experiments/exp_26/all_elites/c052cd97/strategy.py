from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Helper: trailing 1-day lagged close
    c_prev = SHIFT(c, 1)
    
    # 1. Volatility-adjusted intraday/overnight gap
    # Capture information leakage during market closed hours
    gap = (o / c_prev) - 1
    
    # 2. Residualized momentum
    # Estimate market beta on a 252-day window and strip market exposure
    ret = (c / c_prev) - 1
    beta = REGBETA(ret, mkt, 252)
    resid_mom = ret - (beta * mkt)
    mom_factor = EMA(resid_mom, 20)
    
    # 3. Liquidity conditioning via non-linear abnormal turnover
    # Apply SIGNEDPOWER to accentuate high-conviction liquidity intensity
    avg_turnover = TS_SUM(turnover, 60) / 60
    abnormal_vol = SIGNEDPOWER(ZSCORE(turnover / (avg_turnover + 1e-9)), 2)
    
    # 4. Integrate components
    # Interaction of gap, residual momentum, and liquidity strength
    raw_signal = (gap + mom_factor) * abnormal_vol
    
    # 5. Long-window smoothing (120 days) to reduce churn
    # Lowering turnover regularizer cost (0.0025 * annual turnover)
    smoothed = EMA(raw_signal, 120)
    
    # 6. Normalize and return cross-sectional ranking
    # ZSCORE ensures stable cross-sectional distribution, RANK sorts for the book
    return ZSCORE(smoothed)