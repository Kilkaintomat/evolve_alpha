from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure pressure: (Close - VWAP) / Close
    # Captured as a proxy for intraday liquidity imbalances
    pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight gap: (Open - PrevClose) / PrevClose
    # Captures overnight news and positioning risk
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 3. Market Neutralization: Remove market beta exposure
    # Ensures the signal focuses on idiosyncratic relative performance
    beta = REGBETA(ret, mkt_ret, 60)
    neutral_pressure = pressure - (beta * mkt_ret)
    
    # 4. Volatility adjustment: penalize high-volatility assets
    # Improves risk-adjusted ranking stability
    vol = TS_STD(ret, 20)
    combined = (neutral_pressure + gap) / (vol + 1e-9)
    
    # 5. Smooth using DECAYLINEAR(60) to reduce high-frequency noise
    # Longer window stabilizes signal (lower turnover) while preserving trend
    smoothed = DECAYLINEAR(combined, 60)
    
    # Return the ranked cross-section
    # RANK ensures we focus on the relative performance ordering
    return RANK(smoothed)