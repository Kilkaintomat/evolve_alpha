from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Beta Residualization using a 60-bar window for regime responsiveness
    # Shorter window follows the insight that 250-bars is too slow for MOEX volatility
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Institutional Flow Proxy: Price-Volume Divergence
    # Correlation of residual returns with turnover captures liquidity-driven trends
    flow = CORR(resid_ret, turnover, 20)
    
    # 3. Microstructure: Amihud illiquidity shock proxy
    # Captures liquidity demand per unit of volume, effective at identifying regime-specific stress
    amihud = (resid_ret.abs() / (turnover + 1e-9)).rolling(20).mean()
    liq_shock = RANK(amihud)
    
    # 4. Overnight Gap: Incorporate overnight information flow
    # Captures microstructure inefficiencies in price discovery across the close-open interval
    gap = (o / c_prev) - 1
    
    # 5. Additive Composite
    # Combine flow, liquidity shocks, and overnight gaps; scales by a liquidity-based gate
    # Use 20-day rolling ZSCORE for current liquidity regime awareness
    liq_gate = ZSCORE(turnover.rolling(20).mean())
    raw_signal = (RANK(flow) + liq_shock + RANK(gap)) * (0.5 + 0.5 * RANK(liq_gate))
    
    # 6. Temporal Smoothing: 20-bar decay (Reduced from 40)
    # Balances responsiveness to microstructure alpha with lowered turnover penalty
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # Final cross-sectional ZSCORE to prepare for B2 book projection
    return ZSCORE(smoothed)