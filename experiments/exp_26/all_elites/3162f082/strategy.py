from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, CORR, RANK, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # Using adj_close for momentum, open for gap, and value for liquidity analysis
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_lag = c.shift(1)

    # 1. Decomposition: Capture overnight gap and intraday trend separately
    # Overnight: Informational drift; Intraday: Active session sentiment
    overnight = (o / c_lag) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Volume-conviction correlation: Measures flow-price alignment
    # 60-bar window balances trend persistence vs. signal decay
    conviction = CORR(intraday, v, 60)
    raw_mom = (intraday + overnight) * conviction

    # 3. Liquidity conditioning: Rank by inverse turnover to focus on liquid names
    # Prevents portfolio from getting trapped in illiquid, high-spread assets
    liq_factor = 1.0 / (1.0 + RANK(val.rolling(20).median()))

    # 4. Signal synthesis: Combine alpha drivers
    raw_signal = raw_mom * liq_factor
    
    # 5. Smoothing for turnover control: DECAYLINEAR(120) provides better persistence
    # Reduces turnover compared to EMA(60) while maintaining information horizon
    smoothed = DECAYLINEAR(raw_signal, 120)

    # 6. Beta-neutralization: Standardize idiosyncratic return capture
    # Beta estimated on 60 bars to stay reactive to regime changes
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    neutral = smoothed - resid

    # 7. Idiosyncratic volatility-gated scaling
    # Reward low idiosyncratic vol stocks instead of global market regime gating
    idiosyncratic_vol = TS_STD(resid, 20)
    vol_gate = 1.0 / (idiosyncratic_vol + 1e-9)
    final_signal = neutral * vol_gate.clip(0, 5)

    # Final cross-sectional normalization ensures ordinal stability
    return ZSCORE(final_signal)