from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # ZSCORE prevents outlier dominance
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Using log-gap return magnitude instead of sign
    # ZSCORE makes gap magnitudes cross-sectionally comparable
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # Using 60-day REGBETA for more stable, regime-aligned beta estimates
    beta = REGBETA(ret, mkt, 60)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
    # Faster window to react to market shocks and protect the book
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 5. Alpha Assembly: Weighted combination with regime conditioning
    # Shifted weight toward residual return as requested for fundamental idiosyncratic alpha
    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap)
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 6. Smoothing: 80-day EMA to balance turnover and responsiveness
    # Reduced from 150 days to stop signal lag while keeping annual turnover low
    smoothed = EMA(scaled_signal, 80)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)