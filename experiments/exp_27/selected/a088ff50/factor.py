from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Residualized Return for beta-neutral alignment
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Institutional Flow Proxy: Multi-window correlation captures trend persistence
    # Increased window to 60/120 to favour structural signals over daily noise
    flow_short = CORR(resid_ret, val, 60)
    flow_long = CORR(resid_ret, val, 120)
    flow = flow_short + 0.5 * flow_long
    
    # 3. Microstructure: Gap vs Drift decomposition
    # Captured as independent alpha sources
    overnight_gap = (open_p / prev_close) - 1
    intraday_drift = (close / open_p) - 1
    noise_decomp = overnight_gap + intraday_drift
    
    # 4. Liquidity Shock Signal: Amihud-style proxy (Value/Return)
    # Captures liquidity demand/supply imbalance; replaces the volatile Parkinson filter
    amihud = val / (ret.abs() + 1e-9)
    liquidity_shock = RANK(amihud.rolling(20).mean())
    
    # 5. Composite Alpha Mechanism: Multiplicative interaction
    # Using tanh to squash outliers and keep the signal bounded for more consistent ranking
    raw_signal = np.tanh(flow * noise_decomp * liquidity_shock)
    
    # 6. Temporal Smoothing: 60-bar EMA to lower churn and turnover penalty
    # EMA provides a smoother transit between ranks than simple raw signals
    smoothed = EMA(raw_signal, 60)
    
    # 7. Final Cross-Sectional Ranking
    # Output ranking enforces cross-sectional consistency for the beta-neutral book
    return RANK(smoothed)