from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and liquidity analysis
    c = panel['adj_close'].unstack('secid')
    prev_c = SHIFT(c, 1)
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Component 1: Execution pressure (price relative to VWAP)
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # Component 2: Overnight gap behavior (capturing news-driven bias)
    gap_return = (o - prev_c) / (prev_c + 1e-9)
    
    # Component 3: Liquidity-weighted impact bias (using Amihud-like turnover proxy)
    # Higher turnover relative to value implies lower execution friction.
    impact_bias = (val / (v + 1e-9)) / (c + 1e-9) 
    
    # Normalize components using cross-sectional ZSCORE to ensure equal contribution
    z_exec = ZSCORE(exec_pressure)
    z_gap = ZSCORE(gap_return)
    z_impact = ZSCORE(impact_bias)
    
    # Combined microstructure signal: prioritize VWAP efficiency and liquidity
    raw_signal = z_exec + z_gap - z_impact
    
    # Measure Parkinson range volatility for adaptive signal scaling
    # This captures intraday risk without the lag of close-to-close returns
    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
    
    # Apply volatility-weighted decay: less weight in high-volatility, noisy regimes
    # This stabilizes the signal and reduces turnover in volatile market phases
    adaptive_signal = raw_signal / (range_vol + 1e-9)
    
    # Return final cross-sectional rank for long-only book eligibility
    return RANK(adaptive_signal)