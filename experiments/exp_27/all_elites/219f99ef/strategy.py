from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, TS_RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Institutional Flow Proxy: 30-day return-value correlation
    # Captured via ZSCORE to maintain signal magnitude information
    flow = ZSCORE(CORR(ret, val, 30))
    
    # 2. Mean Reversion: 20-day return reversal
    # ZSCORE normalization replaces simple rank to avoid distribution compression
    mean_reversion = -1 * ZSCORE(TS_RANK(ret, 20))
    
    # 3. Dynamic Liquidity Gate: Relative turnover vs 252-day MA
    # Normalizing liquidity identifying shifts in interest relative to the long-term trend
    ma_252 = turnover.rolling(252).mean()
    liq_gate = ZSCORE(np.log1p(turnover / (ma_252 + 1e-9)))
    
    # 4. Composite signal creation using additive structure
    # The interaction with the dynamic liq_gate scales the signal by liquidity conviction
    raw_signal = (flow + mean_reversion) * liq_gate
    
    # 5. Temporal Smoothing: 60-bar EMA to improve stability and lower turnover
    # Increased window to better match the 126-bar fitness block and reduce noise
    smoothed = EMA(raw_signal, span=60)
    
    # Final cross-sectional ranking for beta-neutral projection stability
    return RANK(smoothed)