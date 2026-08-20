from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary data fields for microstructure and momentum
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: VWAP-to-Close deviation
    # Measures intraday price pressure; divergence from VWAP signals mean-reversion or accumulation
    vwap_div = (adj_c - vwap) / (vwap + 1e-9)
    
    # 2. Volatility-Adjusted Momentum
    # Momentum smoothed with EMA, then scaled by trailing volatility to stabilize the signal
    # Reduces sensitivity to regime-specific volatility shocks
    vol_adj_mom = EMA(ret, 20) / (TS_STD(ret, 20) + 1e-9)
    
    # 3. Combine microstructure and momentum components
    # Using rank-based interaction to ensure cross-sectional robustness
    # The factor combines relative price strength with intraday VWAP pressure
    raw_signal = RANK(vol_adj_mom) + RANK(vwap_div)
    
    # 4. Smoothing for Turnover Control
    # DECAYLINEAR (20-day) reduces churn and aligns with informational persistence
    # This keeps turnover lower than the 29.4 signal_turnover_ann observed in the parent
    return DECAYLINEAR(raw_signal, 20)