from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0.0, np.nan)
    usdrub = panel['usdrub'].unstack('secid') # Exogenous macro context
    
    # 1. Microstructure: Amihud illiquidity
    # ZSCORE normalization makes it robust to magnitude scale
    ill = abs(ret) / (val + 1e-9)
    amihud = -ZSCORE(EMA(ill, 20))

    # 2. Overnight component: Gap risk filtered by volatility
    # Scaling reduces exposure to unpredictable overnight gaps
    gap = (o / c.shift(1)) - 1.0
    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
    overnight_gap = ZSCORE(gap / (vol_20d + 1e-9))

    # 3. Structural trend anchor: Distance to 252-day high
    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)

    # 4. Composite signal construction
    # Combined signals ensure balanced contribution via ZSCORE/RANK
    raw_signal = amihud + overnight_gap + dist_to_high

    # 5. Macro-condition tilt: Sensitivity to USDRUB regime
    # Multiplies signal by sign of 20-day FX trend to adapt to macro shocks
    fx_trend = SIGN(usdrub.diff(20))
    tilted_signal = raw_signal * fx_trend

    # 6. Final factor: 40-bar decay to minimize churn and transaction costs
    # Increased window to 40 from 10 to improve turnover/fitness regularizer balance
    final_factor = DECAYLINEAR(ZSCORE(tilted_signal), 40)
    return final_factor