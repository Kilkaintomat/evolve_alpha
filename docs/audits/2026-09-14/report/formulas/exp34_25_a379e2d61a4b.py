from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MAX, TS_MIN, ZSCORE, TS_MEAN, TS_STD, REGBETA, RANK, SIGNEDPOWER, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Extended 150-bar windows for mean reversion and stochastic indicators to improve signal persistence
    denom = TS_MAX(h, 150) - TS_MIN(lo, 150) + 1e-12
    stoch = (c - TS_MIN(lo, 150)) / denom
    
    # 150-bar volume normalization for conviction filtering
    v_norm = RANK(v / (TS_MEAN(v, 150) + 1e-12))
    
    # Include a 5-bar short-term momentum capture
    mom = RANK(DELTA(c, 5))
    
    # Combine stochastic, volume, and momentum signals
    combined = (stoch * v_norm) + (0.5 * mom)
    
    # Volatility normalization to stabilize signal range
    vol_scaler = SIGNEDPOWER(1.0 / (TS_STD(ret, 60) + 1e-12), 0.5)
    scaled_signal = combined * vol_scaler
    
    # Nested residual filtering: first beta pass
    beta1 = REGBETA(scaled_signal, mkt, 120)
    resid1 = scaled_signal - (beta1.shift(1) * mkt)
    
    # Nested residual filtering: second beta pass to purge remaining noise
    beta2 = REGBETA(resid1, mkt, 30)
    final_resid = resid1 - (beta2.shift(1) * mkt)
    
    # Final cross-sectional ranking for stable portfolio positioning
    return RANK(final_resid)