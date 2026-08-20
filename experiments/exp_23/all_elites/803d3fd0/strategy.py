from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # Parkinson range as a robust volatility proxy with longer 126-day lookback to reduce noise
    prange = (h / (lo + 1e-6)).rolling(126).mean()
    
    # Normalize range position by intraday volatility; prevents signal domination by high-vol names
    range_val = ((c - lo) / (h - lo + 1e-6)) / (prange + 1e-6)
    
    # Volume ratio to signal liquidity-driven momentum moves
    vol_ratio = v / v.rolling(60, min_periods=20).mean()
    
    # Overnight sentiment gap; sign reversed to test mean-reversion
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    
    # Composite signal construction
    combined = (range_val * vol_ratio) - gap
    
    # Macro-regime interaction using 60-day trend
    usd_trend = (usd - SHIFT(usd, 60)) / (SHIFT(usd, 60) + 1e-6)
    macro_conditioned = combined * usd_trend
    
    # Increased smoothing window to 90 days to minimize turnover costs
    smoothed = DECAYLINEAR(macro_conditioned, 90)
    
    # Adaptive beta calculation using EMA logic for residualization to local regimes
    # We use a 60-day halflife to allow responsiveness to changing market correlation
    beta_ewm = REGBETA(ret, mkt, 60)
    factor = smoothed - (beta_ewm.shift(1) * mkt)
    
    # Return cross-sectional rank for stable long-only book entry
    return RANK(factor)