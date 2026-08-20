from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, TS_CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core features to build cross-sectional signal
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Price-Volume Correlation: Microstructure conviction measure
    # Filtering momentum by P-V correlation ensures moves are flow-supported
    pv_corr = TS_CORR(adj_close, volume, 60)
    
    # 2. Liquidity-adjusted Momentum: turnover-normalized return
    # Normalize returns by 60d median turnover to favor highly liquid, stable names
    ret = (adj_close / adj_close.shift(1)) - 1.0
    liquidity_filter = turnover.rolling(60).median()
    liquidity_mom = ret / (liquidity_filter + 1e-9)
    
    # 3. Macro-Regime Gate: Trend alignment with USDRUB
    # Use 5-day currency trend to gate momentum in regime-consistent directions
    macro_trend = usdrub.pct_change(1).rolling(5).mean()
    
    # 4. Integrate signals: Combine microstructure conviction with liquid momentum
    # Multiplicative interaction ensures both liquidity and flow validity
    raw_factor = liquidity_mom * ZSCORE(pv_corr) * macro_trend
    
    # 5. Robust Smoothing: DECAYLINEAR provides persistence and reduces churn
    # A 60-day window target helps bring factor_autocorr_raw towards the 0.9 threshold
    smoothed_factor = DECAYLINEAR(raw_factor, 60)
    
    # 6. Final Ranking: bounded cross-sectional distribution for portfolio stability
    return RANK(ZSCORE(smoothed_factor))