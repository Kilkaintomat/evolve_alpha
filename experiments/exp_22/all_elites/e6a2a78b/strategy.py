from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Use Corwin-Schultz spread proxy (high/low ratio) to measure microstructure friction
    # High values indicate wider spreads, typically predicting short-term reversal
    spread_proxy = (h / lo).rolling(window=5).max()
    
    # Abnormal volume identifies sudden institutional demand shocks
    vol_ma = EMA(v, 20)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
    
    # Correlation between spread friction and volume shocks
    # Shorter window (5 days) to capture transient liquidity anomalies
    raw_signal = TS_CORR(RANK(spread_proxy), RANK(abnormal_vol), 5)
    
    # Apply light EMA smoothing to reduce noise without inducing excessive lag
    # EMA window of 5 ensures high agility
    final_factor = EMA(-1.0 * raw_signal, 5)
    
    return final_factor