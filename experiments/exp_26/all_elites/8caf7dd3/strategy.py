from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, EMA, TS_SUM, SHIFT, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    
    # 1. Beta-neutralized Momentum: residualize 20-day trend against market return
    # This ensures the momentum captures idiosyncratic stock performance only
    ret20 = (adj_close / SHIFT(adj_close, 20)) - 1.0
    beta = REGBETA(ret20, mkt_ret, 252)
    residual_mom = ret20 - (SHIFT(beta, 1) * mkt_ret)
    
    # 2. Abnormal Volume: Captures liquidity shocks using normalized turnover
    # SIGNEDPOWER(x, 2) makes the signal sensitive to large positive/negative volume surprises
    avg_turnover = TS_SUM(turnover, 60) / 60
    abnormal_vol = SIGNEDPOWER(ZSCORE(turnover / (avg_turnover + 1e-9)), 2)
    
    # 3. Composite Signal: Interaction of residual momentum with liquidity anomalies
    # The volume component acts as a conviction filter for the residual trend
    raw_signal = residual_mom * abnormal_vol
    
    # 4. Smoothing: Use a long EMA window (120) to enforce low signal turnover
    # This aims for high rank_autocorr and reduced transaction cost regularizer impact
    smoothed = EMA(raw_signal, 120)
    
    # 5. Output: Standardized cross-sectional ranking
    return ZSCORE(smoothed)