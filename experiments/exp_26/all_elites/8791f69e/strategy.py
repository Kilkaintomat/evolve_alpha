from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for microstructure and liquidity analysis
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_lag = c.shift(1)

    # 1. Microstructure Alpha: Intraday drift + Overnight Gap
    # Captured as the sum of intraday price pressure and overnight news impact
    intra_drift = (c / o) - 1.0
    gap = (o / c_lag) - 1.0
    conviction = (ret * v).rolling(20).mean() / (v.rolling(20).mean() + 1e-9)
    micro_signal = (intra_drift + gap) * conviction

    # 2. Liquidity-conditioned trend component
    # Use Amihud measure for stable illiquidity penalty, smoothed
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + 5.0 * amihud)

    # 3. Alpha Synthesis & Smoothing
    # Combine microstructure and trend components with extended 120d decay for persistence
    raw_alpha = micro_signal * liq_factor
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)

    # 4. Beta-Neutralization & Smoothed Volatility Scaling
    # Standardizing risk exposure using rolling OLS beta and EMA-smoothed Parkinson range volatility
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)

    parkinson_vol = ((np.log(h) - np.log(l))**2).rolling(60).mean().pow(0.5)
    # EMA smoothing on volatility prevents spikes in the signal denominator
    smooth_vol = EMA(parkinson_vol, span=60)
    final_signal = neutral_alpha / (smooth_vol + 1e-9)

    # Final cross-sectional normalization for stable, beta-neutral ranking
    return ZSCORE(final_signal)