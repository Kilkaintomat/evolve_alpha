from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives and unstack for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    c = panel['close'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy to estimate liquidity friction
    # Uses high/low ratios over a rolling window to detect transient liquidity shocks
    ratio = (np.log(h / l))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
    
    # 2. Relationship Strength: Correlation between mid-price momentum and volume
    # Longer windows (40d) emphasize persistent structural anomalies over intraday noise
    mid = (h + l) / 2
    adv60 = TS_MEAN(val, 60)
    lhs_signal = TS_CORR(mid, adv60, 40)
    rhs_signal = TS_CORR(l, v, 40)
    
    # 3. Alpha Synthesis: Combine microstructure-spread with volume conviction
    # The spread acts as a gate for the conviction signal to isolate high-friction reversals
    raw_signal = (lhs_signal - rhs_signal) * spread
    
    # 4. Smoothing: EMA reduces signal churn, targeting lower turnover
    # 60d span aligns the information horizon with the regularizer objectives
    smoothed = EMA(raw_signal, 60)
    
    # Return ZSCORE to provide a robust, cross-sectionally stable signal for the B2 book
    return ZSCORE(smoothed)