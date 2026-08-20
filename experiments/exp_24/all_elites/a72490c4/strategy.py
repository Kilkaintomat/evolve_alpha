from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing/volume inputs to wide format
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (21-day window alignment)
    hl_ratio = np.log((h / (lo + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(21).mean()

    # 2. VWAP Divergence: Execution efficiency proxy
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 3. Overnight Gap: Relative trend vs 5-day mean (more predictive than raw gap)
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 4. Beta-neutralization (21-day window alignment)
    beta = REGBETA(ret, mkt, 21)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 5. Volatility Regime: Rank-based scaling to avoid division outliers
    p_vol = hl_ratio.rolling(21).mean()
    vol_dampener = RANK(p_vol / (p_vol.rolling(63).mean() + 1e-6))

    # 6. Macro-Conditioned Tilt: USDRUB sensitivity to decouple from momentum
    usdrub_trend = (usdrub / EMA(usdrub, 252)) - 1.0

    # 7. Alpha Assembly: Rank-blended multi-component signal
    # We mix microstructure signals and apply the macro-tilt to reduce style correlation
    raw_signal = (0.3 * RANK(res_ret) + 0.2 * RANK(pressure) + 0.2 * RANK(gap) - 0.3 * RANK(cs_spread))
    raw_signal = raw_signal * (1.0 + RANK(usdrub_trend)) * (1.0 - vol_dampener)

    # 8. Smoothing: Shortened 21-day EMA to improve responsiveness
    smoothed = EMA(raw_signal, 21)

    # Return final cross-sectional rank for long-only book participation
    return RANK(smoothed)