from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, WMA_CN, REGBETA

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
    c_prev = c.shift(1)

    # 1. Microstructure Alpha: Intraday price pressure and overnight gap
    # Captured as the difference between return and a volume-weighted average price component
    intra_drift = (c / o) - 1.0
    gap = (o / c_prev) - 1.0
    conviction = (ret * v).rolling(20).mean() / (v.rolling(20).mean() + 1e-9)
    micro_signal = (intra_drift * 0.7 + gap * 0.3) * conviction

    # 2. Liquidity-conditioned trend component
    # Use Amihud measure for stable illiquidity penalty
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + 5.0 * amihud)

    # 3. Alpha Synthesis & Stability
    # Combine microstructure and trend components with WMA_CN for persistent ranking
    raw_alpha = micro_signal * liq_factor
    smoothed_alpha = WMA_CN(raw_alpha, 60)

    # 4. Beta-Neutralization & Smoothed Volatility Scaling
    # Standardizing risk exposure using rolling OLS beta
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)

    # Apply EMA smoothed Parkinson range volatility to reduce signal churn
    parkinson_vol = ((np.log(h) - np.log(l))**2).rolling(60).mean().pow(0.5)
    vol_scaler = EMA(parkinson_vol, span=20)
    final_signal = neutral_alpha / (vol_scaler + 1e-9)

    # Final cross-sectional normalization for stable ranking
    return ZSCORE(final_signal)