from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary market data
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure signal: Abnormal volume shock
    # Normalize by 60-bar mean to find institutional interest spikes
    avg_val = TS_MEAN(val, 60)
    vol_shock = val / (avg_val + 1e-9)
    
    # 2. Amihud illiquidity filter
    # Measures cost of trading; use as a negative weight to avoid illiquid names
    amihud = np.abs(ret) / (val + 1e-9)
    
    # 3. Volatility-weighted Macro Regime
    # Use drift normalized by volatility to capture stable currency trends
    drift = usdrub - usdrub.shift(60)
    v_drift = drift / (TS_STD(drift, 60) + 1e-9)
    macro_regime = SIGN(v_drift)
    
    # 4. Composite signal generation
    # Combine microstructure shock, liquidity filter, and macro regime
    # We use a 120-bar decay to force low turnover and prioritize stability
    raw_alpha = (vol_shock - RANK(amihud)) * macro_regime
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # Final cross-sectional rank for stable long-only book ranking
    return RANK(smoothed_alpha)