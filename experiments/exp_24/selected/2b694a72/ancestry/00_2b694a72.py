from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, DECAYLINEAR, REGBETA, RANK
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate beta-neutral returns for idiosyncratic targeting
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta * mkt.shift(1)
    
    # Volume-based signal: volume drop ratio (Alpha158 style)
    dv = v - SHIFT(v, 1)
    vol_signal = TS_SUM(GREATER(-dv, 0.0), 60) / (TS_SUM(dv.abs(), 60) + 1e-12)
    
    # Parkinson volatility: high/low range to capture intraday noise
    parkinson_vol = (h / l).rolling(20).mean()
    
    # Combine: Rank-based idiosyncratic volume reversal, normalized by volatility
    # We use DECAYLINEAR to give more weight to recent market behavior
    raw_alpha = (vol_signal / (parkinson_vol + 1e-12)) * RANK(resid_ret)
    
    # Final signal smoothed with DECAYLINEAR to improve rank stability and reduce turnover
    return DECAYLINEAR(raw_alpha, 60)