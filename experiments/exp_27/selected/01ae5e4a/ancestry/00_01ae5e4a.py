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
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Parkinson vol (20d) for responsive microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # Intraday pressure normalized to isolate directional bias from noise
    intraday_pressure = (c - o) / (vol_adj + 1e-6)
    
    # Overnight Gap component to capture directional overnight jump information
    overnight_gap = (o / (prev_c + 1e-9)) - 1
    
    # Price-volume divergence (VWAP-Close) as a stable microstructure indicator
    # This replaces the noise-heavy Amihud shock, stabilizing the signal ranking
    pv_divergence = (c - vwap) / (c + 1e-6)
    
    # Beta Residualization isoloates idiosyncratic skill over 250d to match simulator beta
    # Alignment ensures consistency and reduces estimation noise in the residual component
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt
    
    # Trend quality using R-squared (20d) acts as a signal reliability filter
    trend_consistency = RSQUARE_T(c, 20)
    
    # Composite Alpha: Combine microstructure, gap, residual, and price-volume divergence.
    # We scale by inverse volatility to penalize risky regimes and prioritize stable alpha.
    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + pv_divergence) * trend_consistency
    vol_scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # Temporal Smoothing: Use EMA(60) to balance signal persistence and turnover reduction.
    # This targets the high signal_turnover_ann penalty by dampening short-term noise.
    smoothed = EMA(vol_scaled_signal, 60)
    
    # Return cross-sectional rank for stable projection into the beta-neutral book.
    return RANK(smoothed)