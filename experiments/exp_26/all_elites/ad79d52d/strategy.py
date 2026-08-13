from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for computation
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Alpha: Intraday and Overnight drift
    # Capture intraday mean reversion potential and overnight sentiment
    intra_drift = (c / o) - 1.0
    overnight_gap = (o / c_prev) - 1.0
    conviction = (ret * v).rolling(20).mean() / (v.rolling(20).mean() + 1e-9)
    micro_signal = (0.7 * intra_drift + 0.3 * overnight_gap) * conviction

    # 2. Liquidity Alpha: Amihud-based illiquidity sensitivity
    # Capture sensitivity to market liquidity shocks
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    mkt_amihud = amihud.mean(axis=1)
    liq_beta = REGBETA(amihud, mkt_amihud, 120)
    liq_alpha = liq_beta * -1.0 # Long liquid-sensitive names, short illiquid ones

    # 3. Alpha Synthesis & Smoothing
    # Use a longer DECAYLINEAR(60) horizon to stabilize turnover
    raw_alpha = (0.5 * micro_signal) + (0.5 * liq_alpha)
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # 4. Beta-Neutralization
    # Estimate beta using a robust 120-day window to reduce noise effects
    beta = REGBETA(ret, mkt, 120)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)

    # 5. Volatility Scaling with EMA-smoothed range
    # Normalize by volatility to ensure cross-sectional stability
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    parkinson = ((np.log(h) - np.log(l))**2).rolling(60).mean().pow(0.5)
    vol_smoothed = EMA(parkinson, span=60)
    final_signal = neutral_alpha / (vol_smoothed + 1e-9)

    # 6. Final cross-sectional normalization
    # RANK ensures we are robust to outliers before the B2 projection
    return RANK(final_signal)