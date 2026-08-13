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
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Beta Residualization to extract idiosyncratic component
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Institutional Flow Proxy: residual return-turnover correlation
    # Measures strength of idiosyncratic institutional participation
    flow = RANK(CORR(resid_ret, val, 30))
    
    # 3. Microstructure: Amihud illiquidity shock proxy
    # Captures liquidity demand per unit of volume; residualized return improves signal quality
    amihud = (resid_ret.abs() / (turnover + 1e-9)).rolling(20).mean()
    liq_shock = RANK(amihud)
    
    # 4. Overnight Gap: Incorporate overnight information flow
    # Captures microstructure inefficiencies in price discovery across the close-open interval
    gap = (o / c_prev) - 1
    
    # 5. Additive Composite
    # Combine flow, liquidity shocks, and overnight gaps; scales by a liquidity gate for conviction
    liq_gate = RANK(turnover.rolling(120).median())
    raw_signal = (flow + liq_shock + RANK(gap)) * (0.5 + 0.5 * liq_gate)
    
    # 6. Temporal Smoothing: 40-bar decay
    # Balances responsiveness to microstructure alpha with turnover penalty
    smoothed = DECAYLINEAR(raw_signal, 40)
    
    # Final cross-sectional ZSCORE to prepare for B2 book projection
    return ZSCORE(smoothed)