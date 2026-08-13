from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate returns for signal generation
    ret = adj_c.pct_change(1)
    
    # 1. Microstructure: Abnormal volume as a proxy for liquidity shocks
    # We compare daily volume to a 60-day mean to detect shifts in participation
    vol_ma = TS_MEAN(v, 60)
    abnormal_vol = v / (vol_ma + 1e-9)
    
    # 2. Liquidity-Beta Mechanism: Idiosyncratic sensitivity to market liquidity shocks
    # Correlating individual return with market-wide abnormal volume helps capture 
    # structural liquidity risk as requested by strategy_mutation insights.
    mkt_vol = TS_MEAN(v.sum(axis=1), 60)
    market_vol_shock = v.sum(axis=1) / (mkt_vol + 1e-9)
    liq_beta = CORR(ret, market_vol_shock, 60)
    
    # 3. Robust Volatility Scaling: Log-transformed Parkinson range (High/Low)
    # Log transformation mitigates sensitivity to outliers in high-volatility regimes
    parkinson = np.log((h / (l + 1e-9)) + 1)
    vol_scale = parkinson.rolling(60).mean() + 1e-6
    
    # 4. Composite signal generation
    # Combine the microstructure-informed liquidity beta with volume shocks
    raw_signal = (liq_beta * abnormal_vol) / vol_scale
    
    # 5. Smoothing and cross-sectional normalization
    # Use 60-day EMA to reduce turnover churn, aligning with turnover_optimization insights
    smoothed = EMA(raw_signal, 60)
    
    # Final ranking for long-only book participation
    return RANK(smoothed)