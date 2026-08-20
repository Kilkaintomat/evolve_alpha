from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    p_c = c.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure Pressure: Price-VWAP deviation normalized by price
    # Captured as the primary mean-reversion signal
    pressure = (c / vwap) - 1
    
    # 2. Overnight Gap: Captures gap-fill persistence
    gap = (o / p_c) - 1
    
    # 3. Liquidity-weighted Flow Proxy: 5-day correlation
    # Faster window catches transient institutional flow shifts
    flow = CORR(ret, vol, 5)
    
    # 4. Volatility Scaling: Normalize by 20-day return risk
    # Reduces sensitivity to high-volatility spikes
    vol_scale = TS_STD(ret, 20) + 1e-9
    
    # 5. Composite Alpha generation: Linear combination to preserve sign
    # Combining flow-weighted pressure and gap dynamics
    raw_signal = (pressure * flow) / vol_scale + gap
    
    # 6. Temporal Smoothing: 20-day EMA to balance responsiveness/churn
    # Faster than previous 30-day window to reduce autocorrelation
    smoothed = EMA(raw_signal, 20)

    # Final cross-sectional ranking ensures stationarity for beta-neutral projection
    return ZSCORE(RANK(smoothed))