from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA, RSQUARE_T, TS_MEAN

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
    
    # 1. Microstructure: Intraday pressure normalized by Parkinson range
    # Parkinson vol (60d) captures microstructure volatility robustly
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj
    
    # 2. Overnight Gap component to capture directional overnight information
    overnight_gap = (o / prev_c) - 1
    
    # 3. Amihud-style illiquidity shock proxy
    # Captures liquidity demand: high impact per volume is a robust risk premium
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = ZSCORE(amihud.rolling(20).mean())
    
    # 4. Beta Residualization to isolate idiosyncratic skill
    # Shorter 60-bar beta window adapts to market regime changes better than 250
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    
    # 5. Path Quality: Trend-consistency check using R^2 (60 bars)
    # Filters out noisy or mean-reverting price action to find sustainable trends
    trend_consistency = RSQUARE_T(c, 60)
    
    # 6. Composite Alpha Construction
    # Combine microstructure, residual, and liquidity risk, weighted by trend quality
    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + liq_shock) * trend_consistency
    
    # 7. Temporal Smoothing
    # DECAYLINEAR(60) reduces turnover and filters short-term microstructure noise
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 8. Cross-sectional ranking
    # Final output is the cross-sectional rank for stable projection
    return RANK(smoothed)