from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format for cross-sectional processing
    # Use adj_close for returns and basic price features
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence using 20-day rolling window to reduce noise
    div = (c - vw) / (c + 1e-9)
    pressure = ZSCORE(div.rolling(20, min_periods=5).mean())

    # 2. Overnight Alpha: Using log-gap return magnitude
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # Use 30-day REGBETA for dynamic adaptation to recent market regimes
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 5. Liquidity Filter: Only trade in liquid regimes to minimize transaction costs
    # Median ruble turnover of last 60 bars used as a proxy for liquidity
    liq_filter = (v.rolling(60, min_periods=30).median() > 1e6).astype(float)
    liq_filter = liq_filter.replace(0, np.nan)

    # 6. Alpha Assembly: Weighted combination with regime conditioning
    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap) * liq_filter
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 7. Smoothing: 50-day EMA to balance responsiveness and turnover
    smoothed = EMA(scaled_signal, 50)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)