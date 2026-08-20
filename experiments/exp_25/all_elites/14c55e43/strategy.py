from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_CORR, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure dynamics
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    
    # 1. Price-Volume Divergence: Institutional Flow Proxy
    # Correlation between return and turnover captures flow pressure persistence.
    # Rolling 20-bar correlation identifies sustainable price-volume relationships.
    flow_conviction = TS_CORR(ret, turnover, 20)
    
    # 2. Volatility Adjustment: Quality Filter
    # Use 5-bar return volatility to penalize noisy/erratic price behavior.
    # Inverting this puts higher 'quality' (stable) trends at the top.
    vol_adj = 1.0 / (TS_STD(ret, 5) + 1e-9)
    
    # 3. Dynamic Signal Composition
    # Combine conviction-weighted flow with trend component (20-day price change).
    momentum_base = close - SHIFT(close, 20)
    raw_signal = momentum_base * flow_conviction * vol_adj
    
    # 4. Smoothing and Normalization
    # Apply a 10-bar EMA to reduce high-frequency noise and churn.
    # ZSCORE ensures cross-sectional stability and rank-based consistency.
    smoothed = EMA(raw_signal, 10)
    return ZSCORE(smoothed)