from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, DECAYLINEAR, REGBETA, WMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for computation
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Alpha: Intraday and Overnight components
    # Capture intraday drift and overnight sentiment gap
    intra_drift = (c / o) - 1.0
    overnight_gap = (o / c_prev) - 1.0
    conviction = (ret * v).rolling(20).mean() / (v.rolling(20).mean() + 1e-9)
    micro_signal = (0.7 * intra_drift + 0.3 * overnight_gap) * conviction

    # 2. Amihud liquidity penalty to ensure idiosyncratic focus
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + 5.0 * amihud)

    # 3. Alpha Synthesis & Smoothing
    raw_alpha = micro_signal * liq_factor
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # 4. Beta-Neutralization
    # Estimate beta and remove market component
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)

    # 5. Volatility Scaling with EMA-smoothed range
    # Reduce scaling noise to stabilize cross-sectional ranks
    parkinson = ((np.log(h) - np.log(l))**2).rolling(60).mean().pow(0.5)
    vol_smoothed = EMA(parkinson, span=60)
    final_signal = neutral_alpha / (vol_smoothed + 1e-9)

    # 6. Final Persistence Gate
    # Use WMA_CN to enforce slow turnover regimen
    persistence_gate = WMA_CN(final_signal, 20)

    # Final cross-sectional normalization for stable ranking
    return ZSCORE(persistence_gate)