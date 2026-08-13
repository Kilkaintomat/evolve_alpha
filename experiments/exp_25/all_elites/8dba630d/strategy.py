from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP pressure using Parkinson range (High-Low)
    # Parkinson range captures intraday liquidity absorption better than return volatility
    parkinson = (h - l) / (c + 1e-9)
    pressure = (c - vwap) / (c * (TS_MEAN(parkinson, 20) + 1e-9))

    # 2. Conviction: Volume/Liquidity shock scaling
    conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    
    # 3. Macro-Conditioning: Interaction with USDRUB
    macro_tilt = TS_CORR(ret, usdrub, 60)
    
    # 4. Overnight Drift: captures information gap
    gap = np.log(o / (c_prev + 1e-9))
    
    # 5. Composite signal: RANK components individually before combining to prevent wash-out
    # This forces components to have equal weight regardless of scale
    raw_signal = RANK(pressure) + RANK(conviction) + RANK(macro_tilt) + RANK(gap)
    
    # 6. Persistence Enforcement: 180-bar DECAYLINEAR
    # Significantly longer window to reduce turnover costs and improve signal-to-noise ratio
    smoothed_alpha = DECAYLINEAR(raw_signal, 180)
    
    # Final cross-sectional ranking
    return RANK(smoothed_alpha)