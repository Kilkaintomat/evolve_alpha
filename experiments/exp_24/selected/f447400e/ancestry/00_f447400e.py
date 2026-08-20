from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (20-day window for responsiveness)
    hl_ratio = np.log((h / (lo + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(20).mean()

    # 2. VWAP Divergence: Execution efficiency proxy
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 3. Overnight Gap: Volume-weighted overnight return
    vol_avg = vol.rolling(20, min_periods=5).mean() + 1e-9
    vol_ratio = vol / vol_avg
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)) * np.log(1 + vol_ratio))

    # 4. Beta-neutralization (40-day window for stability in residual calculation)
    beta = REGBETA(ret, mkt, 40)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 5. Amihud Liquidity: Penalty for thin names to guide execution quality
    amihud = ZSCORE((ret.abs() / (val + 1e-6)).rolling(20).mean())

    # 6. Volatility Regime: Parkinson range stability
    p_vol = hl_ratio.rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 7. Alpha Assembly: Mixed signals with rank-blending to improve cross-sectional robustness
    # Rank-blending ensures outliers in a single signal don't dominate the final cross-section
    raw_signal = (0.3 * RANK(res_ret) + 0.2 * RANK(pressure) + 0.2 * RANK(gap) - 0.3 * RANK(cs_spread)) / (vol_dampener + 1e-6)

    # 8. Smoothing: 60-day EMA to balance signal turnover and recency-weighted ICIR objective
    smoothed = EMA(raw_signal, 60)

    # Return final cross-sectional rank for long-only book participation
    return RANK(smoothed)