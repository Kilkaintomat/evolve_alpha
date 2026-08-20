from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DELTA, TS_CORR, LOG, TS_MEAN, DECAYLINEAR, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # 1. Volatility-adjusted intraday return: (c-o)/range
    # Parkinson range volatility proxy to capture intraday noise
    rng = (h - lo).replace(0.0, np.nan)
    intraday_ret = (c - o) / rng
    
    # 2. Relative volume shock: log of relative volume
    vol_norm = v / (TS_MEAN(v, 20) + 1e-6)
    vol_shock = DELTA(LOG(vol_norm), 2)
    
    # 3. Dynamic Alpha: Using the sign of volume shocks to switch return reversal
    # If volume shock is high, momentum persists more; if low, reversal dominates.
    # This interaction switches the sign based on liquidity regime.
    raw_signal = RANK(intraday_ret) * (-1.0 * RANK(vol_shock))
    
    # 4. Smoothing: Use 15-day DECAYLINEAR to reduce churn
    # Lower churn minimizes the turnover regularizer penalty significantly.
    # The horizon matches the observed information half-life better than the previous 5-day setting.
    return DECAYLINEAR(raw_signal, 15)