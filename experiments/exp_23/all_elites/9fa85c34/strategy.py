from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and context data
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-Conditioned Lead-Lag Mechanism
    # We correlate individual stock returns with the lagged USDRUB FX rate to capture 
    # macro-sensitivity (a type of lead-lag relationship not currently crowded).
    usdrub_ret = usdrub.pct_change(1)
    macro_sensitivity = TS_CORR(ret, usdrub_ret.shift(1), 60)
    
    # 2. Add intraday microstructure pressure
    # Use price deviation from VWAP to capture local liquidity exhaustion
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    liquidity_pressure = (c - vw) / (vw + 1e-12)
    
    # 3. Combine signals and apply heavy smoothing
    # Extended window (180 bars) drastically reduces turnover and improves signal persistence
    combined = macro_sensitivity + liquidity_pressure
    smoothed = DECAYLINEAR(combined, 180)
    
    # 4. Final cross-sectional ranking
    # RANK ensures robustness and aligns with the long-only book requirements
    return RANK(smoothed)