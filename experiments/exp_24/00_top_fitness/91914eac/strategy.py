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

    # 1. Microstructure: Normalized VWAP divergence proxy for execution efficiency
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Gap return anomaly filtered by volume intensity
    vol_avg = vol.rolling(20, min_periods=5).mean() + 1e-9
    vol_ratio = vol / vol_avg
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)) * np.log(1 + vol_ratio))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return for market orthogonality
    beta = REGBETA(ret, mkt, 20)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Amihud Liquidity Measure to penalize execution costs in thin names
    amihud = ZSCORE(abs(ret) / (val + 1e-6))

    # 5. Dynamic Volatility Regime: Parkinson range stability dampener
    # Removed +0.5 constant to prevent excessive signal suppression during low volatility
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 6. Alpha Assembly: Combine idiosyncratic return, microstructure, and gap signals
    raw_signal = (0.4 * res_ret + 0.3 * pressure + 0.3 * gap) - 0.2 * amihud
    scaled_signal = raw_signal / (vol_dampener + 1e-6)

    # 7. Smoothing: Reduced window (60-day) to improve recency-weighted RankICIR capture
    # This balances the turnover penalty while reducing the excessive lag found in the 120-day variant
    smoothed = EMA(scaled_signal, 60)

    # Return cross-sectional rank for long-only book participation
    return RANK(smoothed)