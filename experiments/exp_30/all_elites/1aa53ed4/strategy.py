from __future__ import annotations
import pandas as pd
from helper import RANK, REGBETA, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculating daily return and beta
    ret = c.pct_change(fill_method=None)
    beta = REGBETA(ret, mkt_ret, 250)
    
    # Beta-neutralized return calculation to isolate stock-specific alpha
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # Overnight gap information: (open - prev_close) normalized by volatility-like scale
    gap = (o - prev_c) / (c.rolling(20).std() + 1e-9)
    
    # Volume-weighted momentum component
    vol_weight = vol / vol.rolling(60).mean()
    
    # Blending the residual momentum with gap signal and applying EMA smoothing
    # to reduce turnover (autocorrelation improvement)
    raw_signal = (residual_ret + gap) * vol_weight
    smooth_signal = EMA(raw_signal, 10)
    
    # Final ranking for cross-sectional signal
    return RANK(smooth_signal)