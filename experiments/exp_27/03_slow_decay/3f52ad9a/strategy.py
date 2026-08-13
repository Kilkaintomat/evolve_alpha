from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Parkinson vol (20d) for responsive volatility scaling
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # Intraday pressure component
    intraday_pressure = (c - o) / vol_adj
    
    # Overnight Gap component to capture directional overnight information
    overnight_gap = (o / prev_c) - 1
    
    # Abnormal volume proxy for institutional participation (structural liquidity)
    # Rank-normalized to ensure stable cross-sectional distribution
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = RANK(vol / (vol_ma + 1e-9))
    
    # Beta Residualization for idiosyncratic skill isolation (60d)
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    
    # Trend quality using R-squared (20d) for consistency gating
    trend_consistency = RSQUARE_T(c, 20)
    
    # Composite Alpha: Combine microstructure, gap, residual, and abnormal volume.
    # Inverse volatility scaling protects against noise regimes.
    raw_signal = (intraday_pressure + overnight_gap + RANK(residual) + abnormal_vol) * trend_consistency
    vol_scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # Temporal Smoothing: Use EMA(60) to significantly lower signal noise and turnover.
    smoothed = EMA(vol_scaled_signal, 60)
    
    # Final cross-sectional rank for beta-neutral book stability
    return RANK(smoothed)