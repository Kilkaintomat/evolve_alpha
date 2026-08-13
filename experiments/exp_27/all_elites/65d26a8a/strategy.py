from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized daily intraday pressure
    # Use Parkinson range to scale (c-o) to isolate information-driven price movement
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj
    
    # 2. Idiosyncratic Momentum: Use SLOPE_T to measure residual return persistence
    # This filters out beta-driven noise and focuses on idiosyncratic trend strength
    beta = REGBETA(ret, mkt, 250)
    residuals = ret - beta.shift(1) * mkt
    residual_slope = SLOPE_T(residuals, 40)
    
    # 3. Non-linear Interaction: Combine microstructure pressure with momentum
    # A multiplicative interaction ensures signal exposure only when both components align
    raw_signal = intraday_pressure * residual_slope
    
    # 4. Persistence Filter: Strong smoothing to address high turnover penalty
    # Dual-stage DECAYLINEAR (60, 40) ensures high-quality signal persistence
    smoothed = DECAYLINEAR(DECAYLINEAR(raw_signal, 60), 40)
    
    # 5. Final cross-sectional ranking
    # ZSCORE/RANK ensures stable cross-sectional weights for the B2 book projection
    return ZSCORE(RANK(smoothed))