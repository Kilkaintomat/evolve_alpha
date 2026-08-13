from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for macro-conditioned signal construction
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-Conditioned Tilt: Calculate correlation with USDRUB
    # This captures structural exposure to currency shocks which drive MOEX returns
    macro_beta = TS_CORR(ret, usdrub, 60)
    
    # 2. Trend Anchor: 60-day mean return to provide structural regime awareness
    # Replaces noisy microstructure indicators to stabilize the rank-order
    trend = ret.rolling(60).mean()
    
    # 3. Composite Alpha Construction
    # Combine macro-beta with trend to identify names with structural regime sensitivity
    # We use a simple additive interaction to avoid outlier explosions
    raw_signal = macro_beta + trend
    
    # 4. Temporal Smoothing: 120-day DECAYLINEAR
    # Significantly slows signal churn to reduce turnover costs and improve Martin ratio
    smoothed = DECAYLINEAR(raw_signal, 120)
    
    # 5. Final Ranking
    # Cross-sectional RANK ensures robustness and stability for beta-neutral projection
    return RANK(smoothed)