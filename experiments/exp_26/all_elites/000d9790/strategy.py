from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD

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
    # 60-bar window chosen to balance trend persistence vs. signal decay
    conviction = CORR(intraday, v, 60)
    raw_mom = (intraday + overnight) * conviction

    # 3. Liquidity conditioning: Rank by inverse turnover to focus on liquid names
    # This prevents the portfolio from getting trapped in illiquid, high-spread assets
    # Using value-based turnover to identify institutional pressure
    liq_factor = 1.0 / (1.0 + RANK(val.rolling(20).median()))

    # 4. Signal synthesis: Combine alpha drivers
    raw_signal = raw_mom * liq_factor
    
    # 5. Smoothing for turnover control: 60-bar EMA provides balance
    # 252 was over-smoothing; 60 maintains better information horizon
    smoothed = EMA(raw_signal, span=60)

    # 6. Beta-neutralization: Standardize idiosyncratic return capture
    # Ensures the factor remains focused on stock-specific skill
    beta = REGBETA(ret, mkt, 60)
    neutral = smoothed - (beta.shift(1) * mkt)

    # 7. Volatility-gated scaling: Dampen signal during market shocks
    # Use clipping to prevent extreme weight shifts in volatile regimes
    vol_gate = 1.0 / (TS_STD(mkt, 20) + 1e-9)
    final_signal = neutral * vol_gate.clip(0, 5)

    # Final cross-sectional normalization for stable signal ranking
    return ZSCORE(final_signal)