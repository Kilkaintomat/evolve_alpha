from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, RANK, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs: raw prices and volumes
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Momentum: 60-bar log return, decay-weighted to emphasize recent trend
    momentum = DECAYLINEAR(np.log(c / SHIFT(c, 60)), 60)
    
    # 2. Microstructure: Divergence from VWAP, mean reversion signal
    divergence = DECAYLINEAR((c - vwap) / vwap, 20)
    
    # 3. Overnight Premium: Gap behavior (open minus previous close)
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    
    # Combine signals with weights to balance momentum and microstructure
    raw_signal = RANK(momentum) - RANK(divergence) + RANK(gap)
    
    # 4. Persistence: Mix with past rank to force higher autocorrelation and lower churn
    # This prevents the signal from jumping erratically between bars
    smoothed_signal = 0.8 * raw_signal + 0.2 * SHIFT(raw_signal, 1)
    
    # 5. Return normalized ranking for cross-sectional consistency
    return ZSCORE(smoothed_signal)