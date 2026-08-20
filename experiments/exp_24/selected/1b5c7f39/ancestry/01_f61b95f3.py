from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Beta-neutralization: Remove market beta to focus on idiosyncratic residual return
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Institutional flow pressure: Close-to-VWAP divergence
    div = (c - v) / v
    
    # 3. Overnight Gap: Incorporate gap behavior as a distinct signal
    gap = (o - c.shift(1)) / c.shift(1)
    
    # 4. Adaptive scaling: Volatility-adjusted range using EMA
    range_vol = EMA((h - l) / c, 20)
    
    # 5. Combined Mechanism: Multi-factor signal combining residual return, flow divergence, and gap
    # We use longer DECAYLINEAR to lower turnover and meet the autocorrelation target >= 0.9
    raw_factor = (div + gap) / (range_vol + 1e-9) + res_ret
    smoothed_factor = DECAYLINEAR(raw_factor, 45)
    
    # Return the ranked cross-sectional factor
    return RANK(smoothed_factor)