from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Pressure: Intraday pressure normalized by Parkinson volatility
    # Parkinson range is a more robust volatility measure than simple std dev
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj
    
    # 2. Beta Residualization to isolate idiosyncratic skill
    # Removes market exposure, focusing purely on alpha
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt
    
    # 3. Path Quality: Trend-consistency check using R^2 (60 bars)
    # Filters out noisy or mean-reverting price action to find sustainable trends
    trend_consistency = RSQUARE_T(c, 60)
    
    # 4. Composite Alpha Construction
    # Combine microstructure and residual return, weighted by trend quality
    raw_signal = (intraday_pressure + ZSCORE(residual)) * trend_consistency
    
    # 5. Temporal Smoothing
    # DECAYLINEAR(60) reduces turnover and filters short-term microstructure noise
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 6. Cross-sectional ranking
    # ZSCORE/RANK ensures stable input for the beta-neutral book projection
    return ZSCORE(RANK(smoothed))