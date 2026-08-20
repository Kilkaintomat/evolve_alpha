from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MAX, TS_MIN, TS_MEAN, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract daily OHLCV series for microstructure computation
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['adj_close'].unstack('secid')

    # Corwin-Schultz spread proxy: 2-day high-low log-ratio
    # Measures transaction cost and liquidity risk, highly relevant for MOEX
    log_hl = (np.log(h / l))**2
    # Use 2-day rolling sum for the spread estimator
    spread = (log_hl + log_hl.shift(1)) / 4.0
    
    # Abnormal volume: current volume relative to 60-day trend
    # Identifies institutional liquidity shocks
    vol_ma = TS_MEAN(v, 60)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)

    # Compute alpha as inverse of spread scaled by volume conviction
    # Higher spread (less liquid) penalized, higher abnormal volume magnifies signal
    raw_signal = abnormal_vol / (spread + 1e-9)
    
    # Apply rank-based smoothing and DECAYLINEAR for temporal stability
    # Reducing autocorrelation from previous high-churn levels
    ranked_signal = RANK(raw_signal)
    return DECAYLINEAR(ranked_signal, 10)