from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP pressure
    # Dividing by 20-day return volatility ensures consistent signal scaling across regimes
    pressure = ((c / (vwap + 1e-9)) - 1.0) / (TS_STD(ret, 20) + 1e-9)
    
    # 2. Conviction: Volume/Liquidity shock scaling
    # Weights signal conviction by traded volume relative to recent average to favor liquid entries
    conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    
    # 3. Macro-Conditioning: Interaction with USDRUB
    macro_tilt = TS_CORR(ret, usdrub, 60)
    
    # 4. Overnight Drift: captures information gap
    gap = np.log(o / (c_prev + 1e-9))
    
    # 5. Composite signal: integrate microstructure, volume conviction, and macro tilt
    raw_signal = (pressure * conviction * macro_tilt) + gap
    
    # 6. Persistence Enforcement: 90-bar DECAYLINEAR 
    # Increased window to reduce churn and align with low-turnover fitness objectives
    smoothed_alpha = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional ranking
    return RANK(smoothed_alpha)