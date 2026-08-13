from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack to wide format (begin x secid)
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Price channel range (20-day window to lower turnover compared to 12-day)
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng
    
    # 2. Abnormal volume: shock vs baseline (60-day EMA)
    vol_norm = v / EMA(v, 60)
    
    # 3. Calculate raw factor via correlation of channel position and abnormal volume
    # Use 20-day window for stability
    alpha = -1.0 * TS_CORR(RANK(pos), RANK(vol_norm), 20)
    
    # 4. Smooth the signal using DECAYLINEAR to further reduce trading churn
    smoothed_alpha = DECAYLINEAR(alpha, 10)
    
    # 5. Volatility scale the signal to improve risk-adjusted consistency (Martin ratio correction)
    # Divide by trailing 20-day return volatility
    v_scale = TS_STD(ret, 20).replace(0.0, np.nan)
    return smoothed_alpha / v_scale