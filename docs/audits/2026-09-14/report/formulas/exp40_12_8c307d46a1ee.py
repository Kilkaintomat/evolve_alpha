from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, RANK, REGBETA, EMA, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    mkt = panel["mkt_ret"].unstack("secid")

    # Calculate price midpoint to capture directional movement
    mid = (h + l) / 2
    
    # Momentum component: 5-bar midpoint difference
    mom = mid - SHIFT(mid, 5)
    
    # Mean-reversion component: Short-term reversal (1-bar delta)
    # Adding this diversifies the signal and dampens momentum overshoot
    rev = -1.0 * DELTA(mid, 1)
    
    # Combine momentum and reversal signals
    raw_signal = mom + 0.2 * rev

    # Normalize components using RANK for robust liquidity scaling
    # RANK is chosen here for stability against extreme volume/range values
    range_rank = RANK(h - l)
    vol_rank = RANK(v + 1e-9)
    liq_adj = range_rank / (vol_rank + 1e-9)
    
    # Apply liquidity adjustment
    raw = raw_signal * liq_adj

    # Market Neutralization: Estimate beta with a shorter window (15) 
    # for better responsiveness to hourly market regime changes
    beta = REGBETA(raw, mkt, 15)
    resid = raw - SHIFT(beta, 1) * mkt

    # Smooth with EMA (span 15) for improved signal persistence and responsiveness
    # EMA is preferred over SMA_CN to reduce lag and signal autocorrelation
    factor = EMA(resid, 15)

    # Apply cross-sectional ZSCORE to stabilize final factor distribution
    return ZSCORE(factor)