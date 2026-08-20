from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, TS_MEAN, SHIFT, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for per-security processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure friction: VWAP divergence from close
    # Institutional liquidity pressure captured by the deviation of execution price (VWAP) relative to close
    vwap_div = (vwap / (close + 1e-9)) - 1.0
    
    # 2. Information Asymmetry: Overnight gap trend
    # Using a 3-bar EMA to capture fast mean-reversion in overnight sentiment
    gap = (open_p / SHIFT(close, 1)) - 1.0
    gap_signal = EMA(gap, 3)
    
    # 3. Liquidity sensitivity: Correlation of returns to turnover
    # Measures how much price returns are driven by volume, indicating liquidity-conditioned trading
    liq_beta = CORR(ret, vol, 20)
    
    # 4. Rank-based fusion to avoid outlier distortion (nonlinear interaction)
    # Rank-based fusion stabilizes the signal against non-linear regime shifts
    raw_signal = RANK(vwap_div) + RANK(gap_signal) + RANK(liq_beta)
    
    # 5. Final stabilization: 40-bar smoothing to control turnover
    # Target autocorrelation > 0.9 to align with the 10x-turnover budget
    smoothed_signal = EMA(raw_signal, 40)
    
    # Output cross-sectional ranking
    return RANK(smoothed_signal)