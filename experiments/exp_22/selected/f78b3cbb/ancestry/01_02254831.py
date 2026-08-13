from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, EMA, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Macro-tilt: calculate 20-day trend of USDRUB to condition equity sensitivity
    fx_trend = (fx / fx.shift(20)) - 1.0
    
    # 2. Relative Volume: normalize volume by 60-day mean to handle noise
    v_norm = v / TS_MEAN(v, 60).replace(0.0, np.nan)
    
    # 3. Momentum: 20-day return smoothed by decay
    mom = DECAYLINEAR(c / c.shift(20) - 1.0, 20)
    
    # 4. Signal construction: combine momentum with liquidity-weighted volume shock
    # We sign the trend based on market FX conditions
    raw_signal = RANK(mom) * RANK(v_norm) * np.sign(fx_trend)
    
    # 5. Apply decay to reduce turnover (autocorr improvement)
    # This forces the signal to persist over 20 days rather than flip daily
    final_factor = DECAYLINEAR(raw_signal, 20)
    
    return RANK(final_factor)