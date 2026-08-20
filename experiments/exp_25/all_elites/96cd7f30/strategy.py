from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Price divergence relative to VWAP
    # Measures intraday mean-reversion pressure
    pressure = (c / vwap) - 1.0
    
    # 2. Macro-Conditioning: Interaction with USDRUB
    # Captures correlation between returns and currency risk
    macro_tilt = TS_CORR(ret, usdrub, 60)
    
    # 3. Overnight Drift: captures information gap
    # Provides distinct source of alpha from intraday
    gap = np.log(o / (c_prev + 1e-9))
    
    # 4. Integrate signals via multiplicative and additive components
    # Multiplicative interaction with macro_tilt anchors the pressure signal
    raw_signal = (pressure * macro_tilt) + gap
    
    # 5. Persistence Enforcement: 30-bar DECAYLINEAR
    # Balances responsiveness with turnover reduction
    smoothed_alpha = DECAYLINEAR(raw_signal, 30)
    
    # Final cross-sectional ranking
    return RANK(smoothed_alpha)