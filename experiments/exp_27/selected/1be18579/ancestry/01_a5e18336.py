from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Flow Proxy: 30-day return-turnover correlation
    # Measures institutional participation strength
    flow = ZSCORE(CORR(ret, val, 30))
    
    # 2. VWAP Pressure: Intraday microstructure signal
    # Deviation from vwap captures short-term price pressure relative to institutional execution
    pressure = (close - vwap) / (close + 1e-9)
    
    # 3. Amihud illiquidity shock proxy
    # Captures liquidity demand per unit of volume
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(20).mean()
    liq_shock = ZSCORE(amihud)
    
    # 4. Dynamic Liquidity Gate (120-day window for persistence)
    # Filters for names with reliable, persistent liquidity
    liq_gate = ZSCORE(turnover.rolling(120).median())
    
    # 5. Additive Composite
    # Combine flow, pressure, and shocks; weighted to prioritize stable flow signals
    raw_signal = (flow + 0.5 * pressure + 0.5 * liq_shock) * (0.5 + 0.5 * liq_gate)
    
    # 6. Temporal Smoothing: 40-bar decay
    # Adjusted to 40 bars to balance responsiveness with turnover penalty
    smoothed = DECAYLINEAR(raw_signal, 40)
    
    # Final transformation for rank-based stability in projection space
    return ZSCORE(smoothed)