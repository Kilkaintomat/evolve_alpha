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

    # 1. Microstructure Alpha: Intraday price pressure
    # Captured as the difference between return and a volume-weighted average price component
    intra_drift = (c / o) - 1.0
    conviction = (ret * v).rolling(20).mean() / (v.rolling(20).mean() + 1e-9)
    micro_signal = intra_drift * conviction

    # 2. Liquidity-conditioned trend component
    # Use Amihud measure for stable illiquidity penalty
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + 5.0 * amihud)

    # 3. Alpha Synthesis & Smoothing
    # Combine microstructure and trend components with moderate decay
    raw_alpha = micro_signal * liq_factor
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # 4. Beta-Neutralization & Volatility Scaling
    # Standardizing risk exposure using rolling OLS beta and Parkinson range volatility
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)

    parkinson_vol = ((np.log(h) - np.log(l))**2).rolling(60).mean().pow(0.5)
    final_signal = neutral_alpha / (parkinson_vol + 1e-9)

    # Final cross-sectional normalization for stable ranking
    return ZSCORE(final_signal)