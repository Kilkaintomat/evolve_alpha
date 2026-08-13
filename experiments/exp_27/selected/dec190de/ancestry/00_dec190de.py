from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Microstructure: overnight gap return persistence
    # Gap return captures information flow outside of main trading hours
    gap = (o / c.shift(1)) - 1
    
    # 2. Microstructure: VWAP Pressure (Close vs VWAP)
    # Measures intraday price positioning to identify liquidity-driven imbalances
    vwap_pressure = (c / vw) - 1
    
    # 3. Abnormal Volume: Normalized by 60 day mean
    # Indicates significant changes in market participant interest
    abnormal_vol = v / TS_MEAN(v, 60)
    
    # 4. Volatility Scaling: Intraday range to normalize signals
    # Range captures the intensity of price discovery
    range_vol = (h - l) / c
    norm_vol = range_vol.rolling(60).mean()
    
    # Factor construction: blend of gap persistence and vwap pressure, 
    # weighted by abnormal volume and smoothed by EMA to ensure signal stability.
    # Using 60-day windows to align with liquidity and persistence requirements.
    factor = (RANK(gap) * 0.4 + RANK(vwap_pressure) * 0.6) * abnormal_vol
    smoothed_factor = EMA(factor / (norm_vol + 1e-6), 20)
    
    return RANK(smoothed_factor)