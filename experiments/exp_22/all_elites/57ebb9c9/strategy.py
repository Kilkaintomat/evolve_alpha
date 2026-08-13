from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_RANK, DECAYLINEAR, EMA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to (begin x secid) for vector operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Liquidity-adjusted Momentum: ret / amihud
    ret = adj_c.pct_change(fill_method=None)
    amihud = ret.abs() / (val + 1e-6)
    mom = EMA(ret, 20)
    mom_factor = mom / (EMA(amihud, 20) + 1e-9)
    
    # 2. Intraday Support: low/close percentile rank (20d)
    # Captures relative price support within the recent trading range
    support = TS_RANK(lo / c, 20)
    
    # 3. Volatility Normalization: Parkinson Range (60d)
    # Dampens the signal in high-volatility environments to protect tail risk
    parkinson_vol = (TS_MAX(hi, 60) - TS_MIN(lo, 60)) / c
    vol_norm = 1.0 / (EMA(parkinson_vol, 60) + 1e-9)
    
    # Combine components: add support-rank to mom-factor, then scale by volatility
    combined = (RANK(mom_factor) + RANK(support)) * vol_norm
    
    # Use DECAYLINEAR(60) to ensure signal smoothness and reduce churn
    # 60-day window aligns with structural alpha persistence and lowers turnover
    return DECAYLINEAR(combined, 60)