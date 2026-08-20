from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for microstructure/macro signal
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: VWAP divergence (Measures liquidity provision cost)
    # Divergence from VWAP is more predictive of short-term reversal than raw volume correlation
    divergence = (c - vw) / (vw + 1e-9)
    
    # 2. Macro-Conditioning: Relative Strength to USDRUB trend
    # Use 60-day window to capture regime shifts in liquidity during macro shocks
    macro_trend = TS_MEAN(usdrub.pct_change(1), 60)
    macro_sens = REGBETA(divergence, usdrub, 60)
    
    # 3. Combine signals: macro-sensitive liquidity divergence
    # Residualize against market to ensure pure stock-specific alpha
    raw_signal = divergence * macro_sens
    beta_est = REGBETA(raw_signal, mkt, 250)
    residual = raw_signal - (beta_est.shift(1) * mkt)
    
    # 4. Smoothing: High-window EMA to reduce churn and increase stability
    # Window of 60 days to meet autocorr >= 0.9 target and reduce turnover regularizer
    smoothed = EMA(residual, 60)
    
    # 5. Output: ZSCORE ranking
    # Continuous ranking replaces boolean logic to lower turnover impact
    return ZSCORE(smoothed)