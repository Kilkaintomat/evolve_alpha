from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations; using past-only constraints
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    
    # 1. Residual Momentum with Overnight Component
    # Beta-neutralized 20-day return combined with overnight gap (relative to close)
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    gap = (o / c.shift(1)) - 1.0
    # Combine momentum and gap to capture both trend and overnight mean reversion
    raw_mom = EMA(resid_ret, 20) + 0.5 * gap
    
    # 2. Adaptive Liquidity Gating
    # Use Amihud as a proxy for liquidity; flip logic to capture reversal in illiquid assets
    amihud = (ret.abs() / val)
    liquidity_rank = RANK(amihud)
    # Conditional gate: flip sign if illiquidity is high, otherwise maintain trend
    gate = 1.0 - 2.0 * liquidity_rank
    
    # 3. Volatility Normalization
    # Normalize using 60-day realized volatility to scale signal strength by regime
    vol = TS_STD(ret, 60).replace(0, np.nan)
    
    # 4. Composite Construction
    # Combine the gated momentum with volatility scaling for uniform signal impact
    signal = (ZSCORE(raw_mom) * gate) / (vol + 1e-9)
    
    # 5. Smoothing with shorter window to boost responsiveness (autocorr control)
    # Reducing window from 40 to 15 reduces lag while maintaining persistence
    return EMA(signal, 15)