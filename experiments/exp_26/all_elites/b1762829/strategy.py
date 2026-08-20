from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Liquidity-conditioned microstructure pressure
    # Calculate pressure as Close-VWAP divergence, scaled by a proxy for illiquidity (median absolute return / value)
    # This ensures that pressure is interpreted differently in liquid vs illiquid regimes
    illiquidity_proxy = (ret.abs() / (val + 1e-9)).rolling(60).median()
    pressure = (c - vw) / (c + 1e-9)
    liquidity_adj_pressure = pressure / (illiquidity_proxy + 1e-9)
    
    # 2. Volatility-scaled gap reversal
    # Capture overnight gap and scale by inverse volatility to prioritize stable regimes
    gap = (o / SHIFT(c, 1)) - 1
    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-9)
    gap_signal = gap * vol_scaler
    
    # 3. Composite mechanism generation
    # Combine the microstructure signal with the volatility-scaled gap signal
    # Use EMA(60) for both to satisfy signal_turnover_ann constraints and persist information
    raw_signal = (EMA(gap_signal * EMA(vol, 40), 60) - EMA(liquidity_adj_pressure, 60))
    
    # 4. Final normalization
    # Single final ZSCORE preserves conviction magnitude and ensures stability for B2 projection
    return ZSCORE(raw_signal)