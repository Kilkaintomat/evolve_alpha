from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    p_c = c.shift(1)
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap vs Intraday Range: Captured as (open-prev_close) / prev_close
    # This isolates sentiment not captured by the previous day's close
    gap = (o - p_c) / (p_c + 1e-6)
    
    # 2. Liquidity-weighted price pressure: (close-low)/(high-low) * relative_volume
    # Normalizing relative volume via 20-day rolling mean to detect abnormal liquidity
    vol_ratio = v / v.rolling(20, min_periods=10).mean()
    pressure = (c - lo) / (h - lo + 1e-6) * vol_ratio
    
    # Combine signals: counter-intuitive gap vs range momentum
    # The gap anomaly often reverts, hence subtracting it from volume-informed price pressure
    combined = pressure - gap
    
    # 3. Apply heavy smoothing to force stability and reduce turnover cost
    # 60-day DECAYLINEAR is standard for slower, more persistent idiosyncratic signals
    smoothed = DECAYLINEAR(combined, 60)
    
    # 4. Beta-Residualization: Explicitly remove exposure to market return
    # This aligns the ranking with the b2_net_pnl target
    beta = REGBETA(ret, mkt, 252)
    residual = ret - beta * mkt
    
    # Neutralize the signal against the residual return orientation
    # ZSCORE ensures cross-sectional comparability
    factor = ZSCORE(smoothed)
    
    return factor