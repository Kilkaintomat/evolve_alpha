from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_CORR, RANK, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional processing
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure Alpha: Volatility-normalized intraday price pressure
    # Normalizing by (hi - lo) provides an ATR-like range adjustment
    intraday_p = ((lo + o) - (2 * vw)) / (hi - lo + 1e-9)
    
    # Volatility scaling: divide by 60-day return volatility to improve Martin ratio
    # This forces the signal to discount performance delivered via excessive risk-taking
    vol_scale = TS_STD(ret, 60)
    scaled_p = intraday_p / (vol_scale + 1e-9)
    
    # 2. Volume-conditioned conviction signal
    # Identifying liquidity-driven trends through correlation of returns and turnover
    conviction = TS_CORR(ret, val, 20)
    
    # 3. Consolidated smoothing for persistence
    # Removed redundant EMA layers to improve ic_decay_horizon and signal responsiveness
    s1 = DECAYLINEAR(RANK(scaled_p), 30)
    s2 = DECAYLINEAR(RANK(conviction), 30)
    
    # 4. Final Alpha Construction
    # ZSCORE ensures stable cross-sectional ranking for the beta-neutral book
    combined = s1 + s2
    
    return ZSCORE(combined)