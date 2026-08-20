from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Parkinson vol (20d) for responsive microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # Intraday pressure (c-o) normalized to isolate directional bias from noise
    intraday_pressure = (c - o) / (vol_adj + 1e-6)
    
    # Overnight Gap component to capture directional overnight jump information
    overnight_gap = (o / (prev_c + 1e-9)) - 1
    
    # Amihud liquidity shock proxy to target microstructure frictions
    amihud = ret.abs() / (turnover + 1e-6)
    liq_shock = ZSCORE(amihud.rolling(20).mean())
    
    # Beta Residualization isoloates idiosyncratic skill over 60d window
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    
    # Trend quality using R-squared (20d) acts as a signal reliability filter
    trend_consistency = RSQUARE_T(c, 20)
    
    # Composite Alpha: Combine microstructure, gap, residual, and liquidity shocks.
    # We scale the entire composite by inverse volatility to penalize risky regimes.
    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + liq_shock) * trend_consistency
    vol_scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # Temporal Smoothing: Use EMA(60) to balance signal persistence and turnover reduction.
    # Increasing window from 30 to 60 explicitly targets the high signal_turnover_ann reported.
    smoothed = EMA(vol_scaled_signal, 60)
    
    # Return cross-sectional rank for stable projection into the beta-neutral book.
    return RANK(smoothed)