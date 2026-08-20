from __future__ import annotations
import pandas as pd
from helper import REGBETA, TS_MEAN, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary series for calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Beta-Neutralization: Remove market beta to focus on residual alpha
    # Estimate beta over a 250-bar rolling window to ensure regime consistency
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    residual_ret = ret - beta * mkt_ret
    
    # 2. Microstructure Alpha: Overnight gap signal
    # Capture mean reversion from overnight price jumps
    gap = (o - c.shift(1)) / c.shift(1)
    
    # 3. Microstructure Alpha: Intraday VWAP divergence
    # Captures price pressure vs volume-weighted execution cost
    price_pressure = (c - vwap) / vwap
    
    # 4. Combined Factor Construction
    # Combine the residual momentum with microstructure signals
    # Use 50-bar EMA to smooth the signal and reduce turnover regularizer penalty
    raw_signal = EMA(residual_ret - gap + price_pressure, 50)
    
    # Return cross-sectional rank for stable long-only book ranking
    return RANK(raw_signal)