from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, SHIFT, EMA, CORR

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
    # Increased EMA window to 20 to capture structural overnight sentiment rather than noise
    gap = (open_p / SHIFT(close, 1)) - 1.0
    gap_signal = EMA(gap, 20)
    
    # 3. Liquidity sensitivity: Correlation of returns to turnover
    # Measures how much price returns are driven by volume, indicating liquidity-conditioned trading
    liq_beta = CORR(ret, vol, 20)
    
    # 4. Rank-based fusion with ZSCORE normalization
    # ZSCORE ensures that individual components have comparable impact before aggregation
    raw_signal = ZSCORE(vwap_div) + ZSCORE(gap_signal) + ZSCORE(liq_beta)
    
    # 5. Final stabilization: 80-bar smoothing to control turnover
    # Target autocorrelation >= 0.9 to align with the 10x-turnover budget and reduce churn
    smoothed_signal = EMA(raw_signal, 80)
    
    # Output cross-sectional ranking
    return RANK(smoothed_signal)