from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, WMA_CN, REGBETA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: focus on adj_close for returns and volume for liquidity
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Alpha: Intraday drift and overnight gap
    # Using 20-day conviction to weight the components
    intra_drift = (c / o) - 1.0
    gap = (o / c_prev) - 1.0
    conviction = (ret * v).rolling(20).mean() / (v.rolling(20).mean() + 1e-9)
    micro_signal = (intra_drift * 0.5 + gap * 0.5) * conviction

    # 2. Liquidity conditioning: 60-day median Amihud measure
    # Stable illiquidity penalty to dampen noise in low-liquidity stocks
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + 5.0 * amihud)

    # 3. Path Quality Control: Distance-to-High filter
    # Prevents signal initiation in stocks currently at max drawdown / high vol regimes
    dist_to_high = c / (TS_MAX(c, 252) + 1e-9)

    # 4. Alpha Synthesis & Smoothing
    # Extended WMA_CN to 120 days to significantly reduce signal turnover
    raw_alpha = micro_signal * liq_factor * dist_to_high
    smoothed_alpha = WMA_CN(raw_alpha, 120)

    # 5. Beta-Neutralization
    # Removed market exposure to isolate stock-specific alpha
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)

    # 6. Volatility Scaling
    # Use EMA with 60-day span for Parkinson vol to match smoothing horizon
    parkinson_vol = ((np.log(h) - np.log(l))**2).rolling(60).mean().pow(0.5)
    vol_scaler = EMA(parkinson_vol, span=60)
    final_signal = neutral_alpha / (vol_scaler + 1e-9)

    # Output cross-sectional ZSCORE for normalized portfolio ranking
    return ZSCORE(final_signal)