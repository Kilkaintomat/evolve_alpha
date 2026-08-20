from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core datasets to wide format
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Price Decomposition: Capture overnight gaps and intraday momentum
    c_prev = c.shift(1)
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)
    trend = 0.4 * gap + 0.6 * intraday

    # 2. Microstructure: Volume-price conviction
    # Measures conviction in the trend; volatility-adjusted to avoid noise
    conviction = CORR(ret, v, 60)

    # 3. Non-linear Volatility Normalization
    # Parkinson range/volatility ZSCORE scaling for cross-sectional stability
    log_range_sq = (np.log(h / (l + 1e-9)))**2
    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
    vol_scaler = ZSCORE(parkinson_vol.apply(np.sqrt))
    
    # 4. Adaptive Macro/Regime Gate (Brent-volatility interaction)
    # Uses Brent volatility to scale signal strength; less sensitive than hard gates
    brent_vol = (brent / brent.shift(60) - 1.0).abs()
    regime_gate = 1.0 / (1.0 + brent_vol.rolling(60).mean())

    # 5. Composite Momentum with regime gating and smoothing
    # Smoothing with 90-day EMA to reduce signal turnover (target <10x)
    raw_signal = (trend * conviction) * regime_gate / (vol_scaler + 2.0)
    smoothed_signal = EMA(raw_signal, 90)

    # 6. Beta-Neutralization: Remove market beta component to isolate alpha
    # Beta estimated via 60-day rolling window to match momentum horizon
    beta = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta.shift(1) * mkt)

    # 7. Final cross-sectional standardization
    return ZSCORE(neutral_signal)